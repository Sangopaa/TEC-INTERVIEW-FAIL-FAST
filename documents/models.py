from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth.models import AbstractUser

import uuid


class Company(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username


class BusinessEntity(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.UUIDField()
    content_object = GenericForeignKey("content_type", "object_id")


class Document(models.Model):
    PENDING, APPROVED, REJECTED = "P", "A", "R"
    VALIDATION_STATUS_CHOICES = [
        (PENDING, "Pendiente"),
        (APPROVED, "Aprobado"),
        (REJECTED, "Rechazado"),
    ]
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    entity = models.ForeignKey(BusinessEntity, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    size_bytes = models.PositiveIntegerField()
    bucket_key = models.CharField(max_length=512)
    hash = models.CharField(max_length=128, blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    validation_status = models.CharField(
        max_length=1, choices=VALIDATION_STATUS_CHOICES, blank=True, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)


class ValidationFlow(models.Model):
    document = models.OneToOneField(
        Document, on_delete=models.CASCADE, related_name="validation_flow"
    )
    enabled = models.BooleanField(default=False)


class ValidationStep(models.Model):
    PENDING, APPROVED, REJECTED = "P", "A", "R"
    STATUS_CHOICES = [
        (PENDING, "Pendiente"),
        (APPROVED, "Aprobado"),
        (REJECTED, "Rechazado"),
    ]

    flow = models.ForeignKey(
        ValidationFlow, on_delete=models.CASCADE, related_name="steps"
    )
    order = models.PositiveIntegerField()
    approver = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default=PENDING)

    class Meta:
        ordering = ["order"]


class ValidationAction(models.Model):
    APPROVE, REJECT = "A", "R"
    STEP_ACTION_CHOICES = [
        (APPROVE, "Aprobar"),
        (REJECT, "Rechazar"),
    ]
    step = models.ForeignKey(
        ValidationStep, on_delete=models.CASCADE, related_name="actions"
    )
    actor = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=1, choices=STEP_ACTION_CHOICES)
    reason = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
