"""
Celery Tasks for Dental Management System
Background tasks for appointment reminders, reports, and notifications
"""

try:
    from celery import shared_task
    CELERY_AVAILABLE = True
except ImportError:
    # Celery not available, create a dummy decorator
    CELERY_AVAILABLE = False
    def shared_task(func):
        """Dummy decorator when celery is not available"""
        return func

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta
from home.models import bookappointment, DoctorDetail, UserDetail
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_appointment_reminders():
    tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
    ids = bookappointment.objects.filter(appdate=tomorrow, reminder_sent_at__isnull=True).values_list("pk", flat=True)
    ids = list(ids)
    if settings.ENABLE_NO_SHOW_PRIORITIZATION:
        try:
            from clinic_ai.prediction import train_and_predict
            probabilities = {row["appointment_id"]: row["value"] for row in train_and_predict()["rows"]}
            ids.sort(key=lambda appointment_id: probabilities.get(appointment_id, 0), reverse=True)
        except Exception:
            logger.warning("No-show prediction unavailable; continuing ordinary reminders")
    count = 0
    for appointment_id in ids:
        if send_appointment_reminder_24hrs.run(appointment_id):
            count += 1
    return count


@shared_task
def send_appointment_reminder_24hrs(appointment_id):
    from django.db import transaction
    with transaction.atomic():
        appointment = bookappointment.objects.select_for_update().filter(
            pk=appointment_id, reminder_sent_at__isnull=True
        ).first()
        if not appointment:
            return False
        try:
            delivered = send_mail(
                "Dental appointment reminder",
                f"Your appointment is scheduled for {appointment.appdate} at {appointment.apptime}.",
                settings.DEFAULT_FROM_EMAIL, [appointment.useremail], fail_silently=False,
            )
        except Exception:
            logger.warning("Reminder email delivery failed")
            return False
        if delivered != 1:
            return False
        appointment.reminder_sent_at = timezone.now()
        appointment.save(update_fields=["reminder_sent_at"])
        return True


@shared_task
def cleanup_old_sessions():
    """Clean expired sessions and rate-limit buckets daily."""
    from home.models import RateLimitBucket
    RateLimitBucket.objects.filter(expires_at__lte=timezone.now()).delete()
    try:
        from django.core.management import call_command
        call_command('clearsessions')
        logger.info("Old sessions cleaned up")
        return "Sessions cleaned"
    except Exception as e:
        logger.error("Notification task result")
        return "Task failed"


@shared_task
def generate_daily_reports():
    """Send doctors a daily schedule notice without patient details."""
    try:
        today = datetime.today().strftime('%Y-%m-%d')
        doctors = DoctorDetail.objects.all()
        
        sent_count = 0
        for doctor in doctors:
            # Get today's appointments for this doctor
            appointments = bookappointment.objects.filter(
                doctoremail=doctor.email,
                appdate=today
            )
            
            if appointments.exists():
                report = f"You have {appointments.count()} appointment(s) on {today}. Sign in to your clinic dashboard to view the schedule."
                
                # Send email
                try:
                    delivered = send_mail(
                        subject=f"Daily Schedule - {today}",
                        message=report,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[doctor.email],
                        fail_silently=False,
                    )
                    sent_count += int(delivered == 1)
                except Exception as e:
                    logger.error("Notification task result")
        
        logger.info(f"Sent {sent_count} daily reports")
        return f"Sent {sent_count} reports"
        
    except Exception as e:
        logger.error("Notification task result")
        return "Task failed"


@shared_task
def send_welcome_email(user_email, user_name):
    """
    Send welcome email to new users
    Called asynchronously after registration
    """
    try:
        delivered = send_mail(
            subject="Welcome to Dental Management System",
            message=f"""
            Hi {user_name},
            
            Welcome to Dental Management System!
            
            Thank you for registering with us. We're excited to help you maintain your dental health.
            
            You can now:
            - Book appointments with top dentists
            - View your appointment history
            - Manage your profile
            - Receive appointment reminders
            
            If you have any questions, feel free to contact us.
            
            Best regards,
            Dental Management Team
            """,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            fail_silently=False,
        )
        
        logger.info("Notification task result")
        return "Welcome email accepted" if delivered == 1 else "Email delivery unavailable"
        
    except Exception as e:
        logger.error("Notification task result")
        return "Task failed"


@shared_task
def send_birthday_wishes():
    """
    Send birthday wishes to users
    Runs daily to check for birthdays
    """
    try:
        today = datetime.today()
        today_str = today.strftime('%m-%d')  # MM-DD format
        
        # Get all users with birthday today
        users = UserDetail.objects.all()
        sent_count = 0
        
        for user in users:
            try:
                # Extract month and day from dateofbirth
                if user.dateofbirth:
                    dob_parts = user.dateofbirth.split('-')
                    if len(dob_parts) >= 2:
                        user_birthday = f"{dob_parts[1]}-{dob_parts[2]}"
                        
                        if user_birthday == today_str:
                            delivered = send_mail(
                                subject="Happy Birthday! 🎉",
                                message=f"""
                                Happy Birthday, {user.name}! 🎂
                                
                                Wishing you a wonderful day filled with joy and happiness!
                                
                                
                                Best wishes,
                                Dental Management Team
                                """,
                                from_email=settings.DEFAULT_FROM_EMAIL,
                                recipient_list=[user.email],
                                fail_silently=False,
                            )
                            sent_count += int(delivered == 1)
            except Exception as e:
                logger.error("Notification task result")
        
        logger.info(f"Sent {sent_count} birthday wishes")
        return f"Sent {sent_count} birthday wishes"
        
    except Exception as e:
        logger.error("Notification task result")
        return "Task failed"
@shared_task
def generate_scheduled_reports():
    """Generate due reports into private storage; email a generic completion notice."""
    from django.db import transaction
    from django.db.models import Q
    from home.models import Report, ReportSchedule
    from home.reports import generate_report
    if not settings.ENABLE_PRIVATE_UPLOADS:
        return 0
    now = timezone.now()
    ids = ReportSchedule.objects.filter(is_active=True).filter(
        Q(next_run__isnull=True) | Q(next_run__lte=now)).values_list("pk", flat=True)
    count = 0
    for identifier in list(ids):
        with transaction.atomic():
            schedule = ReportSchedule.objects.select_for_update(skip_locked=True).filter(pk=identifier, is_active=True).first()
            if not schedule or schedule.next_run and schedule.next_run > now:
                continue
            try:
                filename, _ = generate_report(schedule.report_type, "pdf")
            except Exception:
                logger.warning("Scheduled report generation failed")
                continue
            Report.objects.create(report_type=schedule.report_type, title=schedule.get_report_type_display(),
                                  file_format="pdf", file_path=filename, status="completed", completed_at=now)
            schedule.last_run = now
            schedule.next_run = now + timedelta(days={"daily": 1, "weekly": 7, "monthly": 30}[schedule.frequency])
            schedule.save(update_fields=["last_run", "next_run"])
            transaction.on_commit(lambda recipients=schedule.recipients: send_mail(
                "Clinic report available", "An authorized report is ready in the clinic administration workspace.",
                settings.DEFAULT_FROM_EMAIL, [email.strip() for email in recipients.split(",") if email.strip()],
                fail_silently=True))
            count += 1
    return count
