from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from home.models import DoctorDetail, UserDetail, bookappointment, TreatmentPlan, AppointmentWaitlist, RecurringAppointment
from home.appointments import book


@override_settings(SECURE_SSL_REDIRECT=False, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class PortalAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.patient = UserDetail.objects.create(name="Portal Patient", email="portal@synthetic.example.test", contact="1111111111",
            dateofbirth="1995-01-01", gender="Other", address="Synthetic", pincode="000000", password="patient-test-password")
        cls.other = UserDetail.objects.create(name="Other Patient", email="other@synthetic.example.test", contact="2222222222",
            dateofbirth="1995-01-01", gender="Other", address="Synthetic", pincode="000000", password="other-test-password")
        cls.doctor = DoctorDetail.objects.create(name="Portal Doctor", email="doctor@synthetic.example.test", contact="3333333333",
            clinicname="Test clinic", city="Mumbai", experience="10 years", consultationfee="500", password="doctor-test-password")
        get_user_model().objects.create_superuser("portal-admin", "admin@synthetic.example.test", "admin-test-password")

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)

    def csrf(self):
        return self.client.get("/api/v1/web/session/").data["csrf"]

    def sign_in(self, role="patient", email=None, password=None):
        data = {"role": role, "email": email or self.patient.email, "password": password or "patient-test-password"}
        response = self.client.post("/api/v1/web/login/", data, format="json", HTTP_X_CSRFTOKEN=self.csrf())
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["role"], role)
        if role != "admin":
            self.assertTrue(response.cookies["clinic_access"]["httponly"])
            self.assertTrue(response.cookies["clinic_refresh"]["httponly"])
            self.assertNotIn("access", response.data)
            self.assertNotIn("refresh", response.data)
        return response.data["csrf"]

    def post(self, path, data):
        return self.client.post(path, data, format="json", HTTP_X_CSRFTOKEN=self.csrf())

    def date(self):
        return (timezone.localdate()+timedelta(days=3)).isoformat()

    def test_csrf_required_and_browser_login_logout(self):
        response = self.client.post("/api/v1/web/login/", {"role":"patient","email":self.patient.email,"password":"patient-test-password"},format="json")
        self.assertEqual(response.status_code,403)
        self.sign_in()
        self.assertEqual(self.client.get("/api/v1/web/session/").data["user"]["email"], self.patient.email)
        response = self.post("/api/v1/web/logout/", {})
        self.assertEqual(response.status_code,200)
        self.assertIsNone(self.client.get("/api/v1/web/session/").data["user"])

    def test_cookie_refresh_rotation(self):
        self.sign_in()
        old = self.client.cookies["clinic_refresh"].value
        response = self.post("/api/v1/web/refresh/", {})
        self.assertEqual(response.status_code,200,response.data)
        self.assertNotEqual(response.cookies["clinic_refresh"].value,old)
        self.client.cookies["clinic_refresh"] = old
        replay = self.post("/api/v1/web/refresh/", {})
        self.assertIn(replay.status_code,(400,401))

    def test_patient_booking_recurring_waitlist_and_scope(self):
        self.sign_in()
        day = self.date()
        slots = self.client.get(f"/api/v1/web/availability/{self.doctor.email}/?date={day}").data["slots"]
        self.assertIn("10:00 AM",slots)
        payload={"doctor":self.doctor.email,"date":day,"time":"10:00 AM","payment":"Offline Payment"}
        response=self.post("/api/v1/web/book/",payload)
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(self.post("/api/v1/web/book/",payload).status_code,400)
        self.assertEqual(self.post("/api/v1/web/recurring/",{"doctor":self.doctor.email,"frequency":"weekly","start_date":day,"time":"11:00 AM"}).status_code,201)
        self.assertEqual(self.post("/api/v1/web/waitlist/",{"doctor":self.doctor.email,"preferred_date":day}).status_code,201)
        self.assertEqual(RecurringAppointment.objects.count(),1)
        self.assertEqual(AppointmentWaitlist.objects.count(),1)
        self.assertEqual(self.client.get(f"/api/v1/users/{self.other.email}/").status_code,404)
        self.assertEqual(self.post("/api/v1/web/treatment-plan/"+self.other.email+"/",{}).status_code,403)

    def test_doctor_treatment_records_and_completion(self):
        appointment=book(self.patient.email,self.doctor.email,self.date(),"10:00 AM","Offline Payment")
        self.sign_in("doctor",self.doctor.email,"doctor-test-password")
        self.assertEqual(self.post("/api/v1/web/medical-record/"+self.other.email+"/",{"diagnosis":"Denied","treatment_provided":"Denied"}).status_code,403)
        response=self.post("/api/v1/web/medical-record/"+self.patient.email+"/",{"diagnosis":"Synthetic","treatment_provided":"Synthetic"})
        self.assertEqual(response.status_code,201,response.data)
        response=self.post("/api/v1/web/treatment-plan/"+self.patient.email+"/",{"title":"Plan","description":"Synthetic","total_sessions":2,"start_date":self.date(),"estimated_end_date":self.date(),"total_cost":"300"})
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(TreatmentPlan.objects.first().sessions.count(),2)
        self.assertEqual(self.post("/api/v1/web/appointment-actions/"+str(appointment.id)+"/",{"action":"complete","prescription":"Synthetic"}).status_code,200)
        self.assertFalse(bookappointment.objects.filter(pk=appointment.pk).exists())

    def test_admin_dashboard_and_public_privacy(self):
        public=self.client.get("/api/v1/web/public/doctors/").data
        self.assertNotIn("password",public[0])
        self.assertNotIn("contact",public[0])
        self.sign_in("admin","portal-admin","admin-test-password")
        response=self.client.get("/api/v1/web/dashboard/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data["metrics"]["Patients"],2)
        self.assertEqual(self.client.get("/api/v1/web/audit/").status_code,200)

    @patch("clinic_ai.knowledge.retrieve", return_value=[])
    def test_ai_fallback_and_permissions(self, retrieve):
        self.sign_in()
        self.assertEqual(self.post("/api/v1/ai/chat/",{"question":"Clinic hours","consent":True}).status_code,200)
        self.assertEqual(self.client.get("/api/v1/ai/insights/").status_code,403)

    def test_password_reset_and_public_enquiries(self):
        from django.core import mail
        from home.models import DoctorsMessage, UserContacts

        payload = {"name": "Synthetic enquiry", "email": "enquiry@synthetic.example.test",
                   "contact": "1234567890", "message": "Synthetic enquiry"}
        for path, model in (("contact", UserContacts), ("doctor-enquiry", DoctorsMessage)):
            self.assertEqual(self.post(f"/api/v1/web/public/{path}/", payload).status_code, 201)
            self.assertTrue(model.objects.filter(email=payload["email"]).exists())
        with patch("home.web_api.secrets.randbelow", return_value=123456):
            result = self.post("/api/v1/web/reset/request/", {"email": self.patient.email, "role": "patient"})
        self.assertEqual(result.status_code, 200, result.data)
        self.assertIn("223456", mail.outbox[-1].body)
        new_password = "Synthetic-new-password!2026"
        result = self.post("/api/v1/web/reset/confirm/", {"otp": "223456", "password": new_password,
                                                        "confirm_password": new_password})
        self.assertEqual(result.status_code, 200, result.data)
        self.sign_in(password=new_password)

    def test_review_publication_and_waitlist_notification(self):
        from home.models import DoctorRating, Notification, appointmenthistory

        visit = book(self.other.email, self.doctor.email, self.date(), "10:00 AM", "Offline Payment")
        self.sign_in()
        response = self.post("/api/v1/web/waitlist/", {"doctor": self.doctor.email, "preferred_date": self.date(),
                                                       "preferred_time": "10:00 AM"})
        self.assertEqual(response.status_code, 201, response.data)
        from home.appointments import cancel
        cancel(self.other.email, visit.pk)
        self.assertTrue(AppointmentWaitlist.objects.get(patient=self.patient).notified)
        self.assertTrue(Notification.objects.filter(user=self.patient).exists())
        endpoint = f"/api/v1/web/reviews/{self.doctor.email}/"
        self.assertEqual(self.post(endpoint, {"rating": 5, "publish": True}).status_code, 403)
        appointmenthistory.objects.create(username=self.patient.name, useremail=self.patient.email, doctorname=self.doctor.name,
            doctoremail=self.doctor.email, appdate=self.date(), apptime="10:00 AM", consultationfee="500",
            payment="Offline Payment", prescription="Synthetic")
        self.assertEqual(self.post(endpoint, {"rating": 5, "review": "Synthetic review", "publish": True}).status_code, 200)
        public = f"/api/v1/web/public/doctors/{self.doctor.email}/"
        self.assertEqual(self.client.get(public).data["reviews"], [])
        DoctorRating.objects.filter(patient=self.patient).update(public_approved=True)
        self.assertEqual(self.client.get(public).data["reviews"][0]["review"], "Synthetic review")


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.db import close_old_connections
from django.test import TransactionTestCase
from home.appointments import AppointmentError


class ConcurrentBookingTests(TransactionTestCase):
    def test_same_slot_can_only_be_booked_once(self):
        doctor = DoctorDetail.objects.create(name="Concurrent doctor", email="concurrent@synthetic.example.test",
            contact="3333333311", clinicname="Test clinic", city="Mumbai", experience="10 years",
            consultationfee="500", password="synthetic-doctor-password")
        patients = [
            UserDetail.objects.create(name=f"Concurrent {index}", email=f"concurrent{index}@synthetic.example.test",
                contact=f"111111111{index}", dateofbirth="1995-01-01", gender="Other", address="Synthetic",
                pincode="000000", password="synthetic-patient-password")
            for index in range(2)
        ]
        day = (timezone.localdate() + timedelta(days=3)).isoformat()
        barrier = Barrier(2)

        def attempt(email):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                book(email, doctor.pk, day, "10:00 AM", "Offline Payment")
                return True
            except AppointmentError:
                return False
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(attempt, [patient.pk for patient in patients]))
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(bookappointment.objects.filter(doctoremail=doctor.pk, appdate=day, apptime="10:00 AM").count(), 1)
