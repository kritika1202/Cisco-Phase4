from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


class DeviceTests(TestCase):
    def test_model_defaults_uniqueness_and_admin_registration(self):
        device = Device.objects.create(device_id="R-1", device_name="Router",
                                       device_type="Router", ip_address="10.0.0.1",
                                       location="Chennai")
        self.assertEqual(device.status, "Online")
        self.assertEqual(str(device), "R-1 - Router")
        self.assertIn(Device, admin.site._registry)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(device_id="R-1", device_name="Other", device_type="Switch",
                                  ip_address="10.0.0.2", location="Mumbai")

    def test_dashboard_empty_and_populated(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["counts"], {"total": 0, "online": 0, "offline": 0, "locations": 0})
        self.assertContains(self.client.get(reverse("devices:list")), "No devices found.")
        Device.objects.create(device_id="R-1", device_name="Core", device_type="Router",
                              ip_address="10.0.0.1", location="Chennai")
        Device.objects.create(device_id="S-1", device_name="Edge", device_type="Switch",
                              ip_address="10.0.0.2", location="Mumbai", status="Offline")
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.context["counts"], {"total": 2, "online": 1, "offline": 1, "locations": 2})
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_inventory_combined_filters_and_safe_search(self):
        Device.objects.create(device_id="R-1", device_name="Core Router", device_type="Router",
                              ip_address="10.0.0.1", location="Chennai", status="Offline")
        Device.objects.create(device_id="S-1", device_name="Core Switch", device_type="Switch",
                              ip_address="10.0.0.2", location="Mumbai", status="Offline")
        response = self.client.get(reverse("devices:list"), {
            "search": "CORE", "device_type": "Router", "status": "Offline",
        })
        self.assertContains(response, "Core Router")
        self.assertNotContains(response, "Core Switch")
        self.assertContains(self.client.get(reverse("devices:list"), {"search": "mUmbAi"}), "Core Switch")
        self.assertContains(self.client.get(reverse("devices:list"), {"search": "<script>"}), "&lt;script&gt;")

    def test_seed_is_idempotent_and_preserves_existing_device(self):
        Device.objects.create(device_id="RTR-001", device_name="Learner device", device_type="Router",
                              ip_address="10.0.0.1", location="Chennai", status="Offline")
        output = StringIO()
        call_command("seed_devices", stdout=output)
        self.assertIn("Created: 14; existing: 1; current total: 15", output.getvalue())
        output = StringIO()
        call_command("seed_devices", stdout=output)
        self.assertIn("Created: 0; existing: 15; current total: 15", output.getvalue())
        self.assertEqual(Device.objects.get(device_id="RTR-001").device_name, "Learner device")
        self.assertEqual(Device.objects.get(device_id="RTR-001").status, "Offline")

    def test_fresh_seed_has_expected_distribution(self):
        call_command("seed_devices", stdout=StringIO())
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status="Online").count(), 11)
        self.assertEqual(Device.objects.filter(status="Offline").count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)
        for kind in ("Router", "Switch", "Server"):
            self.assertEqual(Device.objects.filter(device_type=kind).count(), 5)

    def test_admin_add_search_and_filter(self):
        user = get_user_model().objects.create_superuser(username="isolated-test-admin", password=None)
        self.client.force_login(user)
        add_url = reverse("admin:devices_device_add")
        response = self.client.post(add_url, {
            "device_id": "ADMIN-1", "device_name": "Admin Router", "device_type": "Router",
            "ip_address": "10.1.1.1", "status": "Online", "location": "Chennai",
            "_save": "Save",
        })
        self.assertEqual(response.status_code, 302)
        response = self.client.get(reverse("admin:devices_device_changelist"), {
            "q": "Admin Router", "device_type__exact": "Router",
        })
        self.assertContains(response, "ADMIN-1")
