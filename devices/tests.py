import ipaddress
from io import StringIO

from django.contrib import admin
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .management.commands.seed_devices import SEED_DEVICES
from .models import Device


class DeviceModelTests(TestCase):
    def make(self, **overrides):
        data = {
            "device_id": "RTR-001",
            "device_name": "Core Router",
            "device_type": Device.DeviceType.ROUTER,
            "ip_address": "10.0.0.1",
            "location": "HQ",
        }
        data.update(overrides)
        return Device.objects.create(**data)

    def test_status_defaults_to_online(self):
        self.assertEqual(self.make().status, Device.Status.ONLINE)

    def test_created_at_is_set(self):
        self.assertIsNotNone(self.make().created_at)

    def test_device_id_is_unique(self):
        self.make()
        with self.assertRaises(IntegrityError):
            self.make(device_name="Duplicate", ip_address="10.0.0.2")

    def test_str(self):
        self.assertEqual(str(self.make()), "RTR-001 - Core Router")

    def test_choices(self):
        self.assertEqual(Device.DeviceType.values, ["Router", "Switch", "Server"])
        self.assertEqual(Device.Status.values, ["Online", "Offline"])


class DeviceAdminTests(TestCase):
    def test_device_registered(self):
        self.assertIn(Device, admin.site._registry)
        self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)

    def test_admin_configuration(self):
        model_admin = admin.site._registry[Device]
        self.assertEqual(
            model_admin.list_display,
            ("device_id", "device_name", "device_type", "ip_address", "status", "location"),
        )
        self.assertEqual(model_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(model_admin.list_filter, ("device_type", "status"))
        self.assertEqual(model_admin.ordering, ("device_id",))


def create_device(**overrides):
    data = {
        "device_id": "RTR-001",
        "device_name": "Core Router",
        "device_type": Device.DeviceType.ROUTER,
        "ip_address": "10.0.0.1",
        "status": Device.Status.ONLINE,
        "location": "HQ",
    }
    data.update(overrides)
    return Device.objects.create(**data)


class DashboardViewTests(TestCase):
    def test_empty_dashboard_shows_zero_counts(self):
        resp = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "devices/dashboard.html")
        self.assertTemplateUsed(resp, "devices/base.html")
        for key in ("total_devices", "online_devices", "offline_devices", "location_count"):
            self.assertEqual(resp.context[key], 0)
        self.assertContains(resp, "No devices yet")

    def test_dashboard_counts_from_orm(self):
        create_device()
        create_device(device_id="SW-001", device_name="Access Switch", device_type="Switch",
                      ip_address="10.0.0.2", location="HQ")
        create_device(device_id="SRV-001", device_name="App Server", device_type="Server",
                      ip_address="10.0.1.5", status="Offline", location="Branch")
        resp = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(resp.context["total_devices"], 3)
        self.assertEqual(resp.context["online_devices"], 2)
        self.assertEqual(resp.context["offline_devices"], 1)
        self.assertEqual(resp.context["location_count"], 2)
        self.assertNotContains(resp, "No devices yet")

    def test_add_device_links_to_admin(self):
        resp = self.client.get(reverse("devices:dashboard"))
        self.assertContains(resp, reverse("admin:devices_device_add"))


class DeviceListViewTests(TestCase):
    def setUp(self):
        create_device()
        create_device(device_id="SW-001", device_name="Access Switch", device_type="Switch",
                      ip_address="10.0.0.2", location="HQ")
        create_device(device_id="SRV-001", device_name="App Server", device_type="Server",
                      ip_address="192.168.5.10", status="Offline", location="Branch Office")
        self.url = reverse("devices:device_list")

    def ids(self, resp):
        return sorted(d.device_id for d in resp.context["devices"])

    def test_inventory_lists_all_columns(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "devices/device_list.html")
        self.assertEqual(len(resp.context["devices"]), 3)
        for text in ("SRV-001", "App Server", "Server", "192.168.5.10", "Offline", "Branch Office"):
            self.assertContains(resp, text)
        self.assertContains(resp, reverse("admin:devices_device_add"))

    def test_search_by_name_id_ip_and_location(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "switch"})), ["SW-001"])
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "rtr-001"})), ["RTR-001"])
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "192.168"})), ["SRV-001"])
        self.assertEqual(self.ids(self.client.get(self.url, {"q": "branch"})), ["SRV-001"])

    def test_filter_by_type_and_status(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"device_type": "Switch"})), ["SW-001"])
        self.assertEqual(self.ids(self.client.get(self.url, {"status": "Offline"})), ["SRV-001"])
        resp = self.client.get(self.url, {"q": "HQ", "device_type": "Router", "status": "Online"})
        self.assertEqual(self.ids(resp), ["RTR-001"])

    def test_filters_preserved_in_form(self):
        resp = self.client.get(self.url, {"q": "HQ", "device_type": "Switch", "status": "Online"})
        self.assertContains(resp, 'value="HQ"')
        self.assertContains(resp, '<option value="Switch" selected>')
        self.assertContains(resp, '<option value="Online" selected>')

    def test_invalid_filter_values_ignored(self):
        resp = self.client.get(self.url, {"device_type": "Toaster", "status": "Bogus"})
        self.assertEqual(len(resp.context["devices"]), 3)
        self.assertEqual(resp.context["selected_type"], "")
        self.assertEqual(resp.context["selected_status"], "")

    def test_search_input_is_escaped(self):
        resp = self.client.get(self.url, {"q": "<script>alert(1)</script>"})
        self.assertNotContains(resp, "<script>alert(1)</script>")
        self.assertContains(resp, "&lt;script&gt;")

    def test_filtered_empty_state(self):
        resp = self.client.get(self.url, {"q": "does-not-exist"})
        self.assertEqual(len(resp.context["devices"]), 0)
        self.assertContains(resp, "No matching devices")

    def test_unfiltered_empty_state(self):
        Device.objects.all().delete()
        resp = self.client.get(self.url)
        self.assertContains(resp, "No devices in inventory")

    def test_get_requests_do_not_modify_records(self):
        self.client.get(self.url, {"q": "HQ", "status": "Offline"})
        self.assertEqual(Device.objects.count(), 3)
        self.assertEqual(Device.objects.filter(status="Offline").count(), 1)


# Django runs these against a throwaway test database, never db.sqlite3.
class SeedDevicesCommandTests(TestCase):
    def seed(self):
        out = StringIO()
        call_command("seed_devices", stdout=out)
        return out.getvalue()

    def test_seed_data_definition(self):
        self.assertEqual(len(SEED_DEVICES), 15)
        ids = [row[0] for row in SEED_DEVICES]
        self.assertEqual(len(set(ids)), 15)
        types = [row[2] for row in SEED_DEVICES]
        for t in Device.DeviceType.values:
            self.assertEqual(types.count(t), 5)
        for row in SEED_DEVICES:
            self.assertTrue(ipaddress.ip_address(row[3]).is_private, row[3])

    def test_fresh_seed_counts(self):
        output = self.seed()
        self.assertIn("Created: 15", output)
        self.assertIn("Already existing: 0", output)
        self.assertIn("Current total devices: 15", output)
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status="Online").count(), 11)
        self.assertEqual(Device.objects.filter(status="Offline").count(), 4)
        self.assertEqual(
            set(Device.objects.values_list("location", flat=True)),
            {"Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai"},
        )
        for t in Device.DeviceType.values:
            self.assertEqual(Device.objects.filter(device_type=t).count(), 5)

    def test_seed_is_idempotent(self):
        self.seed()
        output = self.seed()
        self.assertIn("Created: 0", output)
        self.assertIn("Already existing: 15", output)
        self.assertEqual(Device.objects.count(), 15)

    def test_existing_learner_records_preserved(self):
        learner = create_device(device_id="LRN-001", device_name="Learner Router", location="Pune")
        # Same ID as a seed row but with learner-chosen values; seeding must not overwrite it.
        clash = create_device(device_id="NP-RTR-001", device_name="My Custom Router",
                              ip_address="10.99.0.1", status="Offline", location="Delhi")
        output = self.seed()
        self.assertIn("Created: 14", output)
        self.assertIn("Already existing: 1", output)
        self.assertIn("Current total devices: 16", output)
        clash.refresh_from_db()
        self.assertEqual(clash.device_name, "My Custom Router")
        self.assertEqual(clash.status, "Offline")
        self.assertEqual(clash.location, "Delhi")
        learner.refresh_from_db()
        self.assertEqual(learner.device_name, "Learner Router")

    def test_seed_does_not_touch_users(self):
        User.objects.create_superuser("admin", "admin@example.com", "test-only-pass")
        self.seed()
        self.assertEqual(User.objects.filter(is_superuser=True).count(), 1)

    def test_dashboard_after_seed(self):
        self.seed()
        resp = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(resp.context["total_devices"], 15)
        self.assertEqual(resp.context["online_devices"], 11)
        self.assertEqual(resp.context["offline_devices"], 4)
        self.assertEqual(resp.context["location_count"], 5)

    def test_inventory_filters_after_seed(self):
        self.seed()
        url = reverse("devices:device_list")
        self.assertEqual(len(self.client.get(url, {"status": "Offline"}).context["devices"]), 4)
        self.assertEqual(len(self.client.get(url, {"device_type": "Server"}).context["devices"]), 5)
        self.assertEqual(len(self.client.get(url, {"q": "Mumbai"}).context["devices"]), 3)
        resp = self.client.get(url, {"q": "router", "status": "Online"})
        self.assertEqual(len(resp.context["devices"]), 4)

    def test_admin_search_and_filter_after_seed(self):
        self.seed()
        user = User.objects.create_superuser("admin", "admin@example.com", "test-only-pass")
        self.client.force_login(user)
        url = reverse("admin:devices_device_changelist")
        resp = self.client.get(url, {"q": "NP-SRV"})
        self.assertEqual(resp.context["cl"].result_count, 5)
        resp = self.client.get(url, {"status__exact": "Offline"})
        self.assertEqual(resp.context["cl"].result_count, 4)
        resp = self.client.get(url, {"device_type__exact": "Router"})
        self.assertEqual(resp.context["cl"].result_count, 5)
        self.assertEqual(self.client.get(reverse("admin:devices_device_add")).status_code, 200)
