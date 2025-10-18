from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from apps.api.models import ServiceCategory, ServiceTask


class ServiceRequestTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="pass1234")
        self.client.login(username="testuser", password="pass1234")
        cat = ServiceCategory.objects.create(name="Electrical")
        self.task = ServiceTask.objects.create(
            category=cat,
            title="Light fixture replacement",
            base_price=300,
            estimated_duration_minutes=45,
        )

    def test_create_service_request(self):
        url = reverse("request-list")
        payload = {
            "task_id": self.task.id,
            "address": "123 Main St, City",
            "scheduled_time": (timezone.now() + timezone.timedelta(hours=2)).isoformat(),
        }
        resp = self.client.post(url, payload, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        data = resp.json()
        self.assertEqual(data["task"]["title"], "Light fixture replacement")
        self.assertEqual(data["status"], "pending")
