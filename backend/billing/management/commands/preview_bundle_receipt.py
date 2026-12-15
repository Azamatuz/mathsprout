"""Print a bundle receipt email exactly as it would be sent. It never sends anything.

    python manage.py preview_bundle_receipt parent@example.com sk-grade-7
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from billing.receipts import bundle_receipt
from practice.bundles import get_bundle


class Command(BaseCommand):
    help = "Show the receipt email for a bundle (preview only: nothing is sent)."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("bundle")
        parser.add_argument("--currency", default="CAD", choices=["CAD", "USD"])

    def handle(self, email, bundle, currency, **_):
        b = get_bundle(bundle)
        if b is None:
            raise CommandError(f"Unknown bundle {bundle!r}.")
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError(f"No account with the email {email}.")
        cents = settings.BUNDLE_PRICES.get(b.id, {}).get(currency)
        if cents is None:
            raise CommandError(f"No {currency} price set for {b.id} (settings.BUNDLE_PRICES).")
        msg = bundle_receipt(user, b, cents=cents, currency=currency)
        self.stdout.write(msg.message().as_string())
        self.stdout.write(self.style.WARNING("\n(preview only: not sent)"))
