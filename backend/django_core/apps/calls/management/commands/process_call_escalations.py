"""Management command to process overdue automatic call escalations."""

from django.core.management.base import BaseCommand

from apps.calls.routing import process_due_escalations


class Command(BaseCommand):
    help = "Processes overdue incoming calls (escalates to fallback reps or marks MISSED)."

    def handle(self, *args, **options) -> None:
        results = process_due_escalations()
        self.stdout.write(
            self.style.SUCCESS(f"Processed {len(results)} due call escalation(s).")
        )
