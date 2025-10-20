from __future__ import annotations
from django.conf import settings
from django.db import models
from django.utils import timezone


class ServiceCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    icon = models.CharField(max_length=64, blank=True)  # e.g., 'wrench', 'plug'
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class ServiceTask(models.Model):
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    estimated_duration_minutes = models.PositiveIntegerField(default=60)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["title"]
        unique_together = ("category", "title")

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.category.name} - {self.title}"


class ProviderProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="provider_profile")
    bio = models.TextField(blank=True)
    tasks = models.ManyToManyField(ServiceTask, related_name="providers", blank=True)
    rating = models.FloatField(default=5.0)
    jobs_completed = models.PositiveIntegerField(default=0)
    is_verified = models.BooleanField(default=False)
    phone = models.CharField(max_length=32, blank=True)
    latitude = models.FloatField(default=0.0)
    longitude = models.FloatField(default=0.0)

    class Meta:
        ordering = ["-rating", "-jobs_completed"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Provider {self.user.username}"


class ServiceRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_ASSIGNED = "assigned"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="service_requests")
    task = models.ForeignKey(ServiceTask, on_delete=models.PROTECT, related_name="requests")
    address = models.TextField()
    scheduled_time = models.DateTimeField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    provider = models.ForeignKey(ProviderProfile, on_delete=models.SET_NULL, related_name="requests", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Request #{self.pk} - {self.task.title} ({self.status})"


class Review(models.Model):
    request = models.OneToOneField(ServiceRequest, on_delete=models.CASCADE, related_name="review")
    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField()  # 1-5
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Review {self.rating} for Request {self.request_id}"
