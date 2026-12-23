from django.urls import path
from . import api

urlpatterns = [
    path("chat/", api.chat), path("appointments/", api.appointments), path("confirm/<int:proposal_id>/", api.confirm),
    path("insights/", api.insights), path("summary/<str:patient_email>/", api.summary),
]
