from django.contrib import admin
from .models import ServiceCategory, ServiceTask, ProviderProfile, ServiceRequest, Review


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon")
    search_fields = ("name",)


@admin.register(ServiceTask)
class ServiceTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "base_price", "estimated_duration_minutes", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("title", "description")


@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "rating", "jobs_completed", "is_verified")
    search_fields = ("user__username", "user__email")
    filter_horizontal = ("tasks",)


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "task", "requester", "provider", "status", "scheduled_time", "created_at")
    list_filter = ("status", "task__category")
    search_fields = ("task__title", "requester__username", "provider__user__username")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "provider", "rating", "created_at")
    list_filter = ("rating",)
