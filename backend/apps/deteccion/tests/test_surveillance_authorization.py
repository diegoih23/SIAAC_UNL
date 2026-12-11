from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.autenticacion.models import User
from apps.cultivos.models import Crop, Zone
from apps.deteccion.models import Device
from apps.deteccion.views import DeviceViewSet


class SurveillanceAuthorizationTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.admin = User.objects.create_user(
            username="admin-test", password="pass", role=User.Role.ADMIN
        )
        self.viewer = User.objects.create_user(
            username="viewer-test", password="pass", role=User.Role.VIEWER
        )
        owned = Crop.objects.create(name="Cultivo propio", owner=self.viewer)
        other = Crop.objects.create(name="Cultivo ajeno")
        self.owned_zone = Zone.objects.create(name="Propia", code="OWN", crop=owned)
        self.other_zone = Zone.objects.create(name="Ajena", code="OTHER", crop=other)
        self.owned_device = Device.objects.create(
            name="Propio", device_type=Device.Type.ESP32,
            serial_number="TEST-OWN", zone=self.owned_zone,
        )
        self.other_device = Device.objects.create(
            name="Ajeno", device_type=Device.Type.ESP32,
            serial_number="TEST-OTHER", zone=self.other_zone,
        )

    def test_viewer_list_is_limited_to_assigned_zone(self):
        request = self.factory.get("/api/v1/detection/devices/")
        force_authenticate(request, user=self.viewer)
        response = DeviceViewSet.as_view({"get": "list"})(request)
        self.assertEqual(response.status_code, 200)
        items = response.data.get("results", response.data)
        self.assertEqual([item["id"] for item in items], [self.owned_device.id])

    def test_viewer_cannot_read_or_modify_foreign_surveillance_config(self):
        detail = DeviceViewSet.as_view({"get": "surveillance_config"})
        request = self.factory.get("/api/v1/detection/devices/2/surveillance/config/")
        force_authenticate(request, user=self.viewer)
        response = detail(request, pk=self.other_device.pk)
        self.assertEqual(response.status_code, 404)

        update = DeviceViewSet.as_view({"patch": "update_surveillance_config"})
        request = self.factory.patch(
            "/api/v1/detection/devices/2/surveillance/config/",
            {"surveillance_mode": "CONTINUOUS"},
            format="json",
        )
        force_authenticate(request, user=self.viewer)
        response = update(request, pk=self.other_device.pk)
        self.assertIn(response.status_code, (403, 404))

    def test_unauthenticated_request_is_rejected(self):
        request = self.factory.get("/api/v1/detection/devices/")
        response = DeviceViewSet.as_view({"get": "list"})(request)
        self.assertIn(response.status_code, (401, 403))

    def test_admin_can_see_both_devices(self):
        request = self.factory.get("/api/v1/detection/devices/")
        force_authenticate(request, user=self.admin)
        response = DeviceViewSet.as_view({"get": "list"})(request)
        self.assertEqual(response.status_code, 200)
        items = response.data.get("results", response.data)
        self.assertEqual({item["id"] for item in items},
                         {self.owned_device.id, self.other_device.id})
