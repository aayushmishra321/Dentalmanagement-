from django.urls import path
from . import views

app_name = "clinic_ai"
urlpatterns = [
    path("chat/", views.chat, name="chat"),
    path("appointments/", views.appointments, name="appointments"),
    path("confirm/<int:proposal_id>/", views.confirm_appointment, name="confirm"),
    path("insights/", views.insights, name="insights"),
    path("summary/<str:patient_email>/", views.summary, name="summary"),
]
