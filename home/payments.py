from decimal import Decimal, InvalidOperation
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
import stripe

from home.models import bookappointment, Payment, Notification


class PaymentError(Exception):
    pass


def consultation_amount(appointment):
    try:
        amount = sum((Decimal(part.strip().replace("₹", "")) for part in appointment.consultationfee.split("+")), Decimal("0"))
        if not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal("0.01")) or amount > Decimal("99999999"):
            raise ValueError
        return amount
    except (InvalidOperation, ValueError):
        raise PaymentError("Invalid consultation amount")


def checkout_enabled():
    return bool(settings.STRIPE_SECRET_KEY and settings.STRIPE_WEBHOOK_SECRET
                and (not settings.DEBUG or settings.STRIPE_SECRET_KEY.startswith("sk_test_")))


@transaction.atomic
def pending_payment(request, appointment_id, method):
    if method not in {"cash", "card", "online", "upi"}:
        raise PaymentError("Select a valid payment method")
    appointment = bookappointment.objects.select_for_update().get(pk=appointment_id, useremail=request.session["user_email"])
    previous = Payment.objects.filter(appointment=appointment, payment_status__in=["pending", "completed"]).first()
    if previous and previous.payment_status == "completed":
        return previous
    if previous and previous.payment_method != method:
        raise PaymentError("A payment is already pending. Use the originally selected method.")
    amount = consultation_amount(appointment)
    if method != "cash" and not checkout_enabled():
        raise PaymentError("Online payment is unavailable")
    payment = previous or Payment.objects.create(
        appointment=appointment, patient_id=appointment.useremail, doctor_id=appointment.doctoremail,
        amount=amount, payment_method=method, payment_status="pending",
    )
    return payment


def start_payment(request, appointment_id, method):
    stripe.api_key = settings.STRIPE_SECRET_KEY
    stripe.max_network_retries = 2
    stripe.default_http_client = stripe.RequestsClient(timeout=15)
    payment = pending_payment(request, appointment_id, method)
    if payment.payment_status == "completed" or method == "cash":
        return payment, None
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        return create_checkout(request, payment)


def create_checkout(request, payment):
    if payment.stripe_checkout_session_id:
        session = stripe.checkout.Session.retrieve(payment.stripe_checkout_session_id)
        if session.status == "open":
            return payment, session.url
        if session.status == "complete":
            return payment, None
        payment.payment_status = "cancelled"
        payment.save(update_fields=["payment_status"])
        return payment, None
    frontend = getattr(settings, "FRONTEND_PUBLIC_URL", "").rstrip("/")
    url = f"{frontend}/patient/payment-status/{payment.pk}" if frontend else request.build_absolute_uri(reverse("payment_success", args=[payment.pk]))
    session = stripe.checkout.Session.create(
        mode="payment",
        line_items=[{"price_data": {"currency": settings.STRIPE_CURRENCY,
                      "product_data": {"name": "Dental consultation"},
                      "unit_amount": int(payment.amount * 100)}, "quantity": 1}],
        metadata={"payment_id": str(payment.pk)},
        payment_intent_data={"metadata": {"payment_id": str(payment.pk)}},
        success_url=url,
        cancel_url=url,
        idempotency_key=f"clinic-payment-{payment.pk}",
    )
    payment.stripe_checkout_session_id = session.id
    payment.save(update_fields=["stripe_checkout_session_id"])
    return payment, session.url


@transaction.atomic
def apply_checkout_event(event_type, session):
    payment = Payment.objects.select_for_update().filter(pk=session.get("metadata", {}).get("payment_id")).first()
    if not payment:
        return
    if payment.stripe_checkout_session_id != session["id"]:
        raise PaymentError("Unexpected checkout session")
    if (str(session.get("metadata", {}).get("payment_id")) != str(payment.pk)
            or session.get("currency") != settings.STRIPE_CURRENCY
            or session.get("amount_total") != int(payment.amount * 100)):
        raise PaymentError("Checkout details did not match")
    if payment.payment_status in {"completed", "refunded"}:
        return
    if event_type in {"checkout.session.completed", "checkout.session.async_payment_succeeded"} and session.get("payment_status") == "paid":
        payment.payment_status = "completed"
        payment.verified_at = timezone.now()
        payment.stripe_payment_intent_id = session.get("payment_intent")
        payment.transaction_id = session.get("payment_intent")
        payment.save()
        Notification.objects.create(user=payment.patient, title="Payment confirmed", message="Your payment has been confirmed.", notification_type="payment")
    elif event_type in {"checkout.session.expired", "checkout.session.async_payment_failed"}:
        payment.payment_status = "cancelled" if event_type.endswith("expired") else "failed"
        payment.save(update_fields=["payment_status"])


@transaction.atomic
def apply_refund(charge):
    intent_id = charge.get("payment_intent")
    if not intent_id:
        return
    payment = Payment.objects.select_for_update().filter(stripe_payment_intent_id=intent_id).first()
    if payment and charge.get("refunded") and payment.payment_status == "completed":
        payment.payment_status = "refunded"
        payment.save(update_fields=["payment_status"])
