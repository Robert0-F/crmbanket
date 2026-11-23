"""
Expire overdue holds without deposit.

Schedule (Docker / Windows Task Scheduler / cron):
  every 5–15 minutes:
    python manage.py expire_holds

Docker: also runs once on container start via entrypoint.sh.
Compose ports remain 18081 (SPA) / 18082 (API).
"""

from django.core.management.base import BaseCommand

from crm.services.holds import expire_holds


class Command(BaseCommand):
    help = (
        "Снимает просроченные hold без депозита → draft|cancelled "
        "(HallSettings.hold_expire_to) и пишет EventLog."
    )

    def handle(self, *args, **options):
        expired = expire_holds()
        self.stdout.write(
            self.style.SUCCESS(f"Expired holds: {len(expired)}")
        )
        for event in expired:
            self.stdout.write(f"  #{event.pk} → {event.status}")
