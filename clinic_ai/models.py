from django.db import models
from django.conf import settings
from home.models import UserDetail, DoctorDetail


class KnowledgeDocument(models.Model):
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="knowledge/")
    approved = models.BooleanField(default=False)
    indexed = models.BooleanField(default=False, editable=False)
    indexed_at = models.DateTimeField(null=True, editable=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class KnowledgeChunk(models.Model):
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name="chunks")
    sequence = models.PositiveIntegerField()
    text = models.TextField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["document", "sequence"], name="unique_knowledge_chunk")]


class ChatMessage(models.Model):
    patient = models.ForeignKey(UserDetail, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=[("user", "User"), ("assistant", "Assistant")])
    content = models.TextField()
    citations = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["patient", "-created_at"])]


class AppointmentProposal(models.Model):
    patient = models.ForeignKey(UserDetail, on_delete=models.CASCADE)
    action = models.CharField(max_length=20)
    arguments = models.JSONField()
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True)


class ReviewedSummary(models.Model):
    patient = models.ForeignKey(UserDetail, on_delete=models.CASCADE)
    doctor = models.ForeignKey(DoctorDetail, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True)
