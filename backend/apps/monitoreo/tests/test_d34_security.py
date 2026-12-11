from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from channels.testing import WebsocketCommunicator
from config.asgi import application

from apps.autenticacion.models import User
from apps.monitoreo.services import probe_unregistered_device


class D34SecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="d34-viewer", password="local-only", role=User.Role.VIEWER
        )
        self.client = APIClient()

    def test_invalid_and_expired_jwt_and_unauthenticated_access_are_rejected(self):
        response = self.client.get("/api/v1/auth/me/")
        self.assertIn(response.status_code, (401, 403))

        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)

        token = AccessToken.for_user(self.user)
        token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 401)

    def test_viewer_cannot_manage_users_or_modify_models(self):
        self.client.force_authenticate(user=self.user)
        self.assertIn(
            self.client.get("/api/v1/auth/users/").status_code, (403, 404)
        )
        self.assertIn(
            self.client.post(
                "/api/v1/detection/models/",
                {"name": "injected", "is_active": True},
                format="json",
            ).status_code,
            (403, 405),
        )

    def test_logout_requires_authentication(self):
        self.assertIn(
            self.client.post("/api/v1/auth/logout/", {}, format="json").status_code,
            (401, 403),
        )

    def test_ssrf_rejects_loopback_metadata_and_unapproved_networks(self):
        for address in ("127.0.0.1", "169.254.169.254", "8.8.8.8"):
            result = probe_unregistered_device(address)
            self.assertFalse(result["ok"])
        with patch("apps.monitoreo.services._get_json") as fetch:
            result = probe_unregistered_device("192.0.2.44")
            self.assertFalse(result["ok"])
            fetch.assert_not_called()

    def test_corrupt_image_is_rejected_before_inference(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            "/api/v1/detection/events/analyze/",
            {"image": b"not-a-jpeg"},
            format="multipart",
        )
        self.assertIn(response.status_code, (400, 403))


class D34WebSocketSecurityTests(TransactionTestCase):
    async def test_notifications_websocket_rejects_missing_and_bad_jwt(self):
        for token in ("", "not-a-token"):
            communicator = WebsocketCommunicator(
                application, f"/ws/notifications/?token={token}"
            )
            connected, _ = await communicator.connect()
            self.assertFalse(connected)
            await communicator.disconnect()
