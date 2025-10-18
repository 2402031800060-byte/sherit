from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ProviderProfileViewSet,
    ServiceCategoryViewSet,
    ServiceRequestViewSet,
    ServiceTaskViewSet,
    login,
    register,
    search,
)

router = DefaultRouter()
router.register(r"categories", ServiceCategoryViewSet, basename="category")
router.register(r"tasks", ServiceTaskViewSet, basename="task")
router.register(r"providers", ProviderProfileViewSet, basename="provider")
router.register(r"requests", ServiceRequestViewSet, basename="request")

urlpatterns = [
    path("auth/register/", register, name="register"),
    path("auth/login/", login, name="login"),
    path("search/", search, name="search"),
    path("", include(router.urls)),
]
