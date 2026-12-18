from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


LOCATIONS = ("Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai")
OFFLINE_IDS = {"RTR-002", "RTR-005", "SWT-003", "SRV-003"}


class Command(BaseCommand):
    help = "Add 15 demo devices without changing existing records."

    @transaction.atomic
    def handle(self, *args, **options):
        created = existing = 0
        for prefix, kind in (("RTR", Device.DeviceType.ROUTER),
                             ("SWT", Device.DeviceType.SWITCH),
                             ("SRV", Device.DeviceType.SERVER)):
            for index, location in enumerate(LOCATIONS, start=1):
                device_id = f"{prefix}-{index:03d}"
                _, was_created = Device.objects.get_or_create(
                    device_id=device_id,
                    defaults={
                        "device_name": f"{location} {kind} {index:02d}",
                        "device_type": kind,
                        "ip_address": f"10.{1 if prefix == 'RTR' else 2 if prefix == 'SWT' else 3}.0.{index}",
                        "status": Device.Status.OFFLINE if device_id in OFFLINE_IDS else Device.Status.ONLINE,
                        "location": location,
                    },
                )
                if was_created:
                    created += 1
                else:
                    existing += 1
        self.stdout.write(f"Created: {created}; existing: {existing}; current total: {Device.objects.count()}")
