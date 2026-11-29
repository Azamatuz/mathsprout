from django.db import models


class StripeEvent(models.Model):
    """Stripe webhook events we have handled. Stripe may send an event more than once;
    a repeat is acknowledged and skipped, so nothing (like an email) happens twice."""
    id = models.CharField(max_length=255, primary_key=True)   # evt_...
    type = models.CharField(max_length=100)
    received_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.type} {self.id}"
