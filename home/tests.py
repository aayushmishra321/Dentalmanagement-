from django.contrib.auth.hashers import check_password
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from home.models import UserDetail, DoctorDetail, MedicalRecord, bookappointment


@override_settings(SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ClinicSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for number in (1, 2):
            UserDetail.objects.create(
                email=f"patient{number}@example.test", name=f"Patient {number}", contact=str(number),
                dateofbirth="1990-01-01", gender="Other", address="Synthetic",
                pincode="000000", password="sample-password-long",
            )
        doctor = DoctorDetail.objects.create(
            email="doctor@example.test", name="Test doctor", contact="3", experience="3",
            clinicname="Test clinic", city="Mumbai", consultationfee="500", password="doctor-password-long",
        )
        MedicalRecord.objects.create(patient_id="patient2@example.test", doctor=doctor,
                                     diagnosis="Synthetic", treatment_provided="Synthetic")

    def setUp(self):
        self.client = APIClient()

    def login(self, email="patient1@example.test", user_type="patient", password="sample-password-long"):
        response = self.client.post("/api/v1/auth/login/", {
            "email": email, "password": password, "user_type": user_type,
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response.data

    def test_password_hash_and_token_rotation(self):
        profile = UserDetail.objects.get(pk="patient1@example.test")
        self.assertNotEqual(profile.password, "sample-password-long")
        self.assertTrue(check_password("sample-password-long", profile.password))
        tokens = self.login()
        self.client.credentials()
        refreshed = self.client.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]})
        self.assertEqual(refreshed.status_code, 200, refreshed.data)
        self.assertIn("refresh", refreshed.data)
        replay = self.client.post("/api/v1/auth/refresh/", {"refresh": tokens["refresh"]})
        self.assertEqual(replay.status_code, 401)

    def test_anonymous_cannot_read_medical_records(self):
        self.assertEqual(self.client.get("/api/v1/medical-records/").status_code, 401)

    def test_patient_cannot_access_other_record_or_profile(self):
        self.login()
        response = self.client.get("/api/v1/medical-records/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(self.client.get("/api/v1/users/patient2@example.test/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/statistics/").status_code, 403)

    def test_doctor_scoped_records(self):
        self.login("doctor@example.test", "doctor", "doctor-password-long")
        self.assertEqual(self.client.get("/api/v1/medical-records/").data["count"], 1)

    def test_session_profile_and_reporting_are_private(self):
        session = self.client.session
        session["user_logged_in"] = True
        session["user_email"] = "patient1@example.test"
        from home.authentication import password_signature
        session["clinic_password_signature"] = password_signature(UserDetail.objects.get(pk="patient1@example.test"))
        session.save()
        response = self.client.get("/userdetail/patient2@example.test/")
        self.assertEqual(response.status_code, 403)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(self.client.get("/export-payments-csv/").status_code, 403)
from datetime import timedelta
from unittest.mock import patch
from django.utils import timezone
from home.appointments import book, reschedule, AppointmentError, cancel
from home.payments import apply_checkout_event
from home.models import Payment


class CoreWorkflowTests(TestCase):
    setUpTestData = classmethod(ClinicSecurityTests.setUpTestData.__func__)
    @override_settings(STRIPE_SECRET_KEY="sk_test_example", STRIPE_WEBHOOK_SECRET="whsec_test")
    def test_payment_requires_verified_checkout(self):
        day = (timezone.localdate() + timedelta(days=2)).isoformat()
        appointment = book("patient1@example.test", "doctor@example.test", day, "10:00 AM", "Online Payment")
        payment = Payment.objects.create(appointment=appointment, patient_id=appointment.useremail,
            doctor_id=appointment.doctoremail, payment_method="card", amount=500, stripe_checkout_session_id="cs_test")
        self.assertIsNone(payment.invoice_number)
        event = {"id": "cs_test", "metadata": {"payment_id": str(payment.pk)}, "currency": "inr",
                 "amount_total": 50000, "payment_status": "unpaid", "payment_intent": "pi_test"}
        apply_checkout_event("checkout.session.completed", event)
        payment.refresh_from_db()
        self.assertEqual(payment.payment_status, "pending")
        event["payment_status"] = "paid"
        apply_checkout_event("checkout.session.completed", event)
        apply_checkout_event("checkout.session.completed", event)
        payment.refresh_from_db()
        self.assertEqual(payment.payment_status, "completed")
        self.assertTrue(payment.invoice_number)

    def test_conflict_reschedule_and_cancel(self):
        first = (timezone.localdate() + timedelta(days=2)).isoformat()
        second = (timezone.localdate() + timedelta(days=3)).isoformat()
        appointment = book("patient1@example.test", "doctor@example.test", first, "10:00 AM", "Offline Payment")
        with self.assertRaises(AppointmentError):
            book("patient2@example.test", "doctor@example.test", first, "10:00 Am", "Offline Payment")
        appointment = reschedule("patient1@example.test", appointment.pk, second, "11:00 AM")
        self.assertEqual(appointment.appdate, second)
        cancel("patient1@example.test", appointment.pk)
        self.assertFalse(bookappointment.objects.filter(pk=appointment.pk).exists())


class IntegrationTests(TestCase):
    setUpTestData = classmethod(ClinicSecurityTests.setUpTestData.__func__)

    def test_api_registration_hashes_password(self):
        client = APIClient()
        response = client.post("/api/v1/auth/register/", {
            "name": "Synthetic", "email": "fresh@example.test", "contact": "9",
            "dateofbirth": "2000-01-01", "gender": "Other", "address": "Demo",
            "pincode": "000000", "password": "A-secure-password-2026", "confirm_password": "A-secure-password-2026",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(check_password("A-secure-password-2026", UserDetail.objects.get(pk="fresh@example.test").password))

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_otp_attempts_and_single_use(self):
        from home import security
        user = UserDetail.objects.get(pk="patient1@example.test")
        with patch("home.security.generate_otp", return_value="123456"):
            security.create_2fa_otp(user=user)
        for _ in range(3):
            self.assertFalse(security.verify_2fa_otp("000000", user=user))
        self.assertFalse(security.verify_2fa_otp("123456", user=user))
        with patch("home.security.generate_otp", return_value="456789"):
            security.create_2fa_otp(user=user)
        self.assertTrue(security.verify_2fa_otp("456789", user=user))
        self.assertFalse(security.verify_2fa_otp("456789", user=user))

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_reset_email_failure_removes_challenge(self):
        with patch("home.views.send_mail", side_effect=RuntimeError("SMTP failed")):
            response = self.client.post("/otp/", {"form_type": "useremail", "emailid": "patient1@example.test"})
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("reset_otp", self.client.session)

    @override_settings(STRIPE_WEBHOOK_SECRET="whsec_test")
    def test_stripe_webhook_signature_required(self):
        response = self.client.post("/stripe/webhook/", data="{}", content_type="application/json", HTTP_STRIPE_SIGNATURE="invalid")
        self.assertEqual(response.status_code, 400)


    @override_settings(STRIPE_WEBHOOK_SECRET="whsec_test")
    def test_signed_checkout_webhook(self):
        import hashlib
        import hmac
        import json
        import time
        day = (timezone.localdate() + timedelta(days=4)).isoformat()
        appointment = book("patient1@example.test", "doctor@example.test", day, "10:00 AM", "Online Payment")
        payment = Payment.objects.create(appointment=appointment, patient_id=appointment.useremail,
            doctor_id=appointment.doctoremail, payment_method="card", amount=500, stripe_checkout_session_id="cs_signed")
        payload = json.dumps({"id": "evt_test", "object": "event", "type": "checkout.session.completed",
            "data": {"object": {"id": "cs_signed", "metadata": {"payment_id": str(payment.pk)},
            "currency": "inr", "amount_total": 50000, "payment_status": "paid", "payment_intent": "pi_signed"}}})
        timestamp = int(time.time())
        signature = hmac.new(b"whsec_test", f"{timestamp}.{payload}".encode(), hashlib.sha256).hexdigest()
        header = f"t={timestamp},v1={signature}"
        response = self.client.post("/stripe/webhook/", data=payload, content_type="application/json", HTTP_STRIPE_SIGNATURE=header)
        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.payment_status, "completed")
        self.assertIsNotNone(payment.verified_at)

    @override_settings(RESEND_API_KEY="test-key", DEFAULT_FROM_EMAIL="clinic@example.test")
    @patch("home.email_backend.requests.post")
    def test_https_email_success_and_failure(self, post):
        from django.core.mail import EmailMessage
        from home.email_backend import ResendEmailBackend
        message = EmailMessage("Test", "Synthetic", "clinic@example.test", ["patient@example.test"])
        post.return_value.ok = True
        post.return_value.json.return_value = {"id": "test-id"}
        self.assertEqual(ResendEmailBackend().send_messages([message]), 1)
        post.return_value.ok = False
        post.return_value.status_code = 400
        self.assertEqual(ResendEmailBackend(fail_silently=True).send_messages([message]), 0)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_reminder_is_not_duplicated(self):
        from home.tasks import send_appointment_reminder_24hrs
        appointment = book("patient1@example.test", "doctor@example.test",
                           (timezone.localdate() + timedelta(days=1)).isoformat(), "10:00 AM", "Offline Payment")
        self.assertTrue(send_appointment_reminder_24hrs.run(appointment.pk))
        self.assertFalse(send_appointment_reminder_24hrs.run(appointment.pk))
