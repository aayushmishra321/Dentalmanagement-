from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile

from home.models import UserDetail, DoctorDetail, bookappointment
from clinic_ai.models import KnowledgeDocument, KnowledgeChunk, AppointmentProposal
from clinic_ai import knowledge, booking, analytics


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class AIFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.patient = UserDetail.objects.create(email="patient@example.test", name="Patient", contact="500",
            dateofbirth="1990-01-01", gender="Unknown", address="Synthetic", pincode="000000", password="password")
        cls.other = UserDetail.objects.create(email="other@example.test", name="Other", contact="501",
            dateofbirth="1990-01-01", gender="Unknown", address="Synthetic", pincode="000000", password="password")
        cls.doctor = DoctorDetail.objects.create(email="doctor@example.test", name="Doctor", contact="600",
            experience="5", clinicname="Synthetic clinic", city="Mumbai", consultationfee="500", password="password")

    def login_patient(self):
        session = self.client.session
        session["user_email"] = self.patient.email
        session["user_logged_in"] = True
        from home.authentication import password_signature
        session["clinic_password_signature"] = password_signature(self.patient)
        session.save()

    def test_protected_ai_routes(self):
        self.assertEqual(self.client.get("/ai/chat/").status_code, 403)
        self.login_patient()
        self.assertEqual(self.client.get("/ai/chat/").status_code, 200)
        self.assertEqual(self.client.get("/ai/appointments/").status_code, 200)
        self.assertEqual(self.client.get("/ai/insights/").status_code, 403)

    @patch("clinic_ai.knowledge.retrieve")
    @patch("clinic_ai.knowledge.generate")
    def test_citations_and_hallucination_fallback(self, generate, retrieve):
        document = KnowledgeDocument.objects.create(title="Clinic hours", file="knowledge/test.txt", approved=True, indexed=True)
        chunk = KnowledgeChunk.objects.create(document=document, sequence=0, text="The clinic opens at 10 AM.")
        retrieve.return_value = [chunk]
        generate.return_value = {"answer": "The clinic opens at 10 AM.", "citations": [chunk.pk]}
        answer, citations = knowledge.answer("When does the clinic open?")
        self.assertEqual(answer, generate.return_value["answer"])
        self.assertEqual(citations[0]["title"], document.title)
        generate.return_value = {"answer": "Unsupported result", "citations": [chunk.pk + 10000]}
        self.assertEqual(knowledge.answer("Question"), (knowledge.FALLBACK, []))
        retrieve.return_value = []
        self.assertEqual(knowledge.answer("Question"), (knowledge.FALLBACK, []))

    @patch("clinic_ai.knowledge.qdrant")
    @patch("clinic_ai.knowledge.embedding", return_value=[0.1])
    def test_retrieve_excludes_unapproved_chunks(self, embed, qdrant):
        a = KnowledgeDocument.objects.create(title="Approved", file="knowledge/a.txt", approved=True, indexed=True)
        b = KnowledgeDocument.objects.create(title="Unapproved", file="knowledge/b.txt", approved=False, indexed=True)
        x = KnowledgeChunk.objects.create(document=a, sequence=0, text="Approved")
        y = KnowledgeChunk.objects.create(document=b, sequence=0, text="Unapproved")
        qdrant.return_value = {"result": {"points": [{"id": x.pk}, {"id": y.pk}]}}
        self.assertEqual(knowledge.retrieve("Question"), [x])

    @patch("clinic_ai.booking.generate")
    def test_tool_call_proposal_confirmation_and_replay(self, generate):
        day = (timezone.localdate() + timedelta(days=3)).isoformat()
        generate.return_value = {"name": "book", "args": {"doctor": self.doctor.pk, "date": day, "time": "10:00 AM"}}
        result = booking.execute_request(self.patient, "Book appointment")
        self.assertFalse(bookappointment.objects.exists())
        with self.assertRaises(AppointmentProposal.DoesNotExist):
            booking.confirm(self.other, result["proposal"])
        booking.confirm(self.patient, result["proposal"])
        self.assertEqual(bookappointment.objects.count(), 1)
        with self.assertRaises(ValueError):
            booking.confirm(self.patient, result["proposal"])

    def test_read_only_statistics(self):
        self.assertEqual(analytics.run("top_doctors")["rows"], [])
        with self.assertRaises(ValueError):
            analytics.run("DROP TABLE")

    def test_template_compilation(self):
        from django.template.loader import get_template
        from django.conf import settings
        for template in (settings.BASE_DIR / "templates").glob("*.html"):
            get_template(template.name)


    @patch("clinic_ai.knowledge.qdrant", return_value={})
    @patch("clinic_ai.knowledge.embedding", return_value=[0.1, 0.2])
    def test_document_ingestion_txt_and_pdf(self, embed, qdrant):
        from tempfile import TemporaryDirectory
        from io import BytesIO
        from reportlab.pdfgen import canvas
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            pdf = BytesIO()
            document = canvas.Canvas(pdf)
            document.drawString(50, 750, "Synthetic clinic hours")
            document.save()
            for filename, content in [("clinic.txt", b"Synthetic clinic hours"), ("clinic.pdf", pdf.getvalue())]:
                record = KnowledgeDocument.objects.create(title=filename,
                    file=SimpleUploadedFile(filename, content), approved=True)
                knowledge.ingest(record.pk)
                record.refresh_from_db()
                self.assertTrue(record.indexed)
                self.assertIn("Synthetic clinic hours", record.chunks.first().text)

    def test_optional_no_show_synthetic_evaluation(self):
        import importlib.util
        if not importlib.util.find_spec("pandas") or not importlib.util.find_spec("sklearn"):
            self.skipTest("Optional ML dependencies are not installed")
        from clinic_ai.prediction import train_and_predict
        from home.models import appointmenthistory, AppointmentNoShow
        self.assertIn("Insufficient", train_and_predict()["note"])
        day = timezone.localdate().isoformat()
        appointmenthistory.objects.bulk_create([
            appointmenthistory(username="Synthetic", useremail=self.patient.email, doctorname=self.doctor.name,
                doctoremail=self.doctor.email, appdate=day, apptime="09:00 AM", consultationfee="500",
                payment="Offline Payment", prescription="Synthetic") for _ in range(90)
        ])
        AppointmentNoShow.objects.bulk_create([
            AppointmentNoShow(patient=self.patient, doctor=self.doctor,
                appointment_date=day, appointment_time="05:00 PM") for _ in range(30)
        ])
        bookappointment.objects.create(username=self.patient.name, useremail=self.patient.email,
            doctorname=self.doctor.name, doctoremail=self.doctor.email, clinicname="Synthetic", city="Mumbai",
            appdate=(timezone.localdate()+timedelta(days=1)).isoformat(), apptime="05:00 PM",
            consultationfee="500", payment="Offline Payment")
        result = train_and_predict()
        self.assertIn("baseline", result["metrics"])
        self.assertIn("logistic regression", result["metrics"])
        self.assertEqual(len(result["rows"]), 1)
        self.assertGreaterEqual(result["rows"][0]["value"], 0)
        self.assertLessEqual(result["rows"][0]["value"], 100)
