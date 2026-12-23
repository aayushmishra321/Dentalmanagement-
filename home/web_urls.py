from django.urls import path
from home import web_api as api

urlpatterns = [
    path("session/", api.session), path("refresh/", api.refresh), path("login/", api.login), path("verify/", api.verify), path("logout/", api.logout),
    path("reset/request/", api.reset_request), path("reset/confirm/", api.reset_confirm),
    path("public/contact/", api.enquiry), path("public/doctor-enquiry/", api.enquiry, {"doctor": True}),
    path("public/doctors/", api.public_doctors), path("public/doctors/<str:doctor_email>/", api.public_doctors),
    path("profile/", api.profile), path("security/two-factor/", api.two_factor),
    path("availability/<str:doctor_email>/", api.availability), path("book/", api.book),
    path("appointment-actions/<int:appointment_id>/", api.appointment_action),
    path("recurring/", api.recurring), path("waitlist/", api.waitlist), path("reviews/<str:doctor_email>/", api.review),
    path("medical-record/<str:patient_email>/", api.medical_record),
    path("treatment-plan/<str:patient_email>/", api.treatment_plan),
    path("treatment-session/<int:session_id>/", api.treatment_session),
    path("checkout/<int:appointment_id>/", api.checkout), path("dashboard/", api.dashboard),
    path("search-history/", api.search_history), path("reports/", api.reports),
    path("report-schedules/", api.schedules), path("audit/", api.admin_audit),
]
