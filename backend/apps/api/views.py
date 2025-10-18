from __future__ import annotations
from dataclasses import dataclass
from math import radians, cos, sin, asin, sqrt
from typing import Any

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAdminUser, IsAuthenticated, AllowAny
from rest_framework.response import Response

from .models import ProviderProfile, Review, ServiceCategory, ServiceRequest, ServiceTask
from .pagination import SmallResultsSetPagination
from .permissions import IsAdminOrReadOnly, IsProvider
from .serializers import (
    ProviderProfileSerializer,
    RegisterSerializer,
    ReviewSerializer,
    ServiceCategorySerializer,
    ServiceRequestSerializer,
    ServiceTaskSerializer,
)


# Utility: approximate haversine for distance in km

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    # convert decimal degrees to radians
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    km = 6371 * c
    return km


class ServiceCategoryViewSet(viewsets.ModelViewSet):
    queryset = ServiceCategory.objects.all()
    serializer_class = ServiceCategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = SmallResultsSetPagination


class ServiceTaskViewSet(viewsets.ModelViewSet):
    queryset = ServiceTask.objects.select_related("category").all()
    serializer_class = ServiceTaskSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = SmallResultsSetPagination


class ProviderProfileViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProviderProfile.objects.prefetch_related("tasks").select_related("user").all()
    serializer_class = ProviderProfileSerializer
    permission_classes = [AllowAny]
    pagination_class = SmallResultsSetPagination


class ServiceRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceRequestSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = SmallResultsSetPagination

    def get_queryset(self):
        user = self.request.user
        qs = ServiceRequest.objects.select_related("task", "task__category", "provider", "provider__user")
        if hasattr(user, "provider_profile"):
            return qs.filter(Q(provider=user.provider_profile) | Q(requester=user))
        return qs.filter(requester=user)

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsProvider])
    def assign(self, request, pk=None):
        service_request = self.get_object()
        if service_request.status != ServiceRequest.STATUS_PENDING:
            return Response({"detail": "Request not pending"}, status=400)
        provider_profile = request.user.provider_profile
        service_request.provider = provider_profile
        service_request.status = ServiceRequest.STATUS_ASSIGNED
        service_request.save(update_fields=["provider", "status", "updated_at"])
        serializer = self.get_serializer(service_request, context={"request": request, "show_phone": True})
        return Response(serializer.data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsProvider])
    def complete(self, request, pk=None):
        service_request = self.get_object()
        if service_request.status != ServiceRequest.STATUS_ASSIGNED:
            return Response({"detail": "Request not assigned"}, status=400)
        if service_request.provider != request.user.provider_profile:
            return Response({"detail": "Only assigned provider can complete"}, status=403)
        service_request.status = ServiceRequest.STATUS_COMPLETED
        service_request.save(update_fields=["status", "updated_at"])
        serializer = self.get_serializer(service_request, context={"request": request, "show_phone": True})
        return Response(serializer.data)


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = serializer.save()
    user: User = result["user"]
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "username": user.username, "role": result.get("role")})


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    username = request.data.get("username")
    password = request.data.get("password")
    user = authenticate(username=username, password=password)
    if not user:
        return Response({"detail": "Invalid credentials"}, status=status.HTTP_400_BAD_REQUEST)
    token, _ = Token.objects.get_or_create(user=user)
    role = "provider" if hasattr(user, "provider_profile") else "user"
    return Response({"token": token.key, "username": user.username, "role": role})


@api_view(["POST"])
@permission_classes([AllowAny])
def search(request):
    """Search tasks and nearest providers.

    Body: { query, latitude, longitude, page, page_size }
    """
    query = (request.data.get("query") or "").strip()
    latitude = request.data.get("latitude")
    longitude = request.data.get("longitude")

    task_qs = ServiceTask.objects.select_related("category").filter(is_active=True)
    if query:
        task_qs = task_qs.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(category__name__icontains=query))

    tasks = ServiceTaskSerializer(task_qs[:20], many=True).data

    providers_qs = ProviderProfile.objects.prefetch_related("tasks").select_related("user")
    if query:
        providers_qs = providers_qs.filter(Q(tasks__title__icontains=query) | Q(tasks__category__name__icontains=query)).distinct()

    providers_list = list(providers_qs[:50])

    results: list[dict[str, Any]] = []
    if latitude is not None and longitude is not None:
        try:
            lat = float(latitude)
            lon = float(longitude)
        except (TypeError, ValueError):
            lat = lon = None
        if lat is not None and lon is not None:
            # Compute approximate distances
            ranked = sorted(
                providers_list,
                key=lambda p: haversine(lat, lon, p.latitude, p.longitude),
            )
            providers_list = ranked

    # Serialize providers without phone by default
    providers = ProviderProfileSerializer(providers_list[:20], many=True, context={"show_phone": False}).data

    return Response({"tasks": tasks, "providers": providers})
