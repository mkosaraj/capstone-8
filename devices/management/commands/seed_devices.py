from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device

ONLINE = Device.Status.ONLINE
OFFLINE = Device.Status.OFFLINE
ROUTER = Device.DeviceType.ROUTER
SWITCH = Device.DeviceType.SWITCH
SERVER = Device.DeviceType.SERVER

# (device_id, device_name, device_type, ip_address, status, location)
SEED_DEVICES = [
    ("NP-RTR-001", "chn-core-router-01", ROUTER, "10.10.0.1", ONLINE, "Chennai"),
    ("NP-SW-001", "chn-access-switch-01", SWITCH, "10.10.0.2", ONLINE, "Chennai"),
    ("NP-SRV-001", "chn-app-server-01", SERVER, "10.10.1.10", ONLINE, "Chennai"),
    ("NP-RTR-002", "blr-core-router-01", ROUTER, "10.20.0.1", ONLINE, "Bengaluru"),
    ("NP-SW-002", "blr-access-switch-01", SWITCH, "10.20.0.2", ONLINE, "Bengaluru"),
    ("NP-SRV-002", "blr-db-server-01", SERVER, "10.20.1.10", OFFLINE, "Bengaluru"),
    ("NP-RTR-003", "hyd-edge-router-01", ROUTER, "172.16.30.1", ONLINE, "Hyderabad"),
    ("NP-SW-003", "hyd-dist-switch-01", SWITCH, "172.16.30.2", OFFLINE, "Hyderabad"),
    ("NP-SRV-003", "hyd-monitoring-server-01", SERVER, "172.16.31.10", ONLINE, "Hyderabad"),
    ("NP-RTR-004", "cbe-branch-router-01", ROUTER, "192.168.40.1", OFFLINE, "Coimbatore"),
    ("NP-SW-004", "cbe-access-switch-01", SWITCH, "192.168.40.2", ONLINE, "Coimbatore"),
    ("NP-SRV-004", "cbe-file-server-01", SERVER, "192.168.41.10", ONLINE, "Coimbatore"),
    ("NP-RTR-005", "mum-wan-router-01", ROUTER, "192.168.50.1", ONLINE, "Mumbai"),
    ("NP-SW-005", "mum-core-switch-01", SWITCH, "192.168.50.2", ONLINE, "Mumbai"),
    ("NP-SRV-005", "mum-backup-server-01", SERVER, "192.168.51.10", OFFLINE, "Mumbai"),
]


class Command(BaseCommand):
    help = "Insert 15 NetPulse demo devices. Safe to re-run; existing records are never changed."

    def handle(self, *args, **options):
        created_count = existing_count = 0
        with transaction.atomic():
            for device_id, name, device_type, ip, status, location in SEED_DEVICES:
                _, created = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults={
                        "device_name": name,
                        "device_type": device_type,
                        "ip_address": ip,
                        "status": status,
                        "location": location,
                    },
                )
                if created:
                    created_count += 1
                else:
                    existing_count += 1

        self.stdout.write(f"Created: {created_count}")
        self.stdout.write(f"Already existing: {existing_count}")
        self.stdout.write(self.style.SUCCESS(f"Current total devices: {Device.objects.count()}"))
