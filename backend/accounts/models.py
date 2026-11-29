"""Parent accounts and child profiles.

Only the parent has an email and a password. A child profile is just a
nickname, a grade and an avatar - no birth date, last name, email or photo.
"""
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone

from practice.skills import GRADES


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required.")
        user = self.model(email=email.strip().lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._create_user(email, password, **extra)


def currency_for_country(country: str) -> str:
    return "CAD" if country == "CA" else "USD"


class User(AbstractBaseUser, PermissionsMixin):
    """A parent or teacher. Email is the username (stored lowercase).

    Teachers only print worksheets: they have no child profiles, so nothing
    about their students is ever stored.
    """

    class Role(models.TextChoices):
        PARENT = "parent", "Parent or guardian"
        TEACHER = "teacher", "Teacher"

    class Country(models.TextChoices):
        US = "US", "United States"
        CA = "CA", "Canada"

    class Plan(models.TextChoices):
        FREE = "free", "Free"
        PREMIUM = "premium", "Premium"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PARENT)
    country = models.CharField(max_length=2, choices=Country.choices, default=Country.US)
    plan = models.CharField(max_length=10, choices=Plan.choices, default=Plan.FREE)
    # Billing fields, filled by Stripe webhooks in phase 3.
    stripe_customer_id = models.CharField(max_length=64, blank=True)
    stripe_subscription_id = models.CharField(max_length=64, blank=True)
    subscription_status = models.CharField(max_length=32, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    # Cancelled, but Premium continues until current_period_end (then Stripe ends it).
    cancel_at_period_end = models.BooleanField(default=False)
    # "USD" or "CAD", set from Stripe the first time the family subscribes and never
    # changed after that: a Stripe customer can't switch currency. Blank = not yet chosen.
    currency = models.CharField(max_length=3, blank=True)
    # Optional 4-digit PIN guarding the parent area, stored hashed like a password.
    parent_pin = models.CharField(max_length=128, blank=True)
    guardian_consent_at = models.DateTimeField(null=True, blank=True)

    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    @property
    def billing_currency(self) -> str:
        """The locked currency, or the one that goes with the account's country."""
        return self.currency or currency_for_country(self.country)

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

    @property
    def is_teacher(self) -> bool:
        return self.role == self.Role.TEACHER

    @property
    def has_pin(self) -> bool:
        return bool(self.parent_pin)

    def set_pin(self, raw: str | None):
        self.parent_pin = make_password(raw) if raw else ""

    def check_pin(self, raw: str) -> bool:
        return self.has_pin and check_password(raw, self.parent_pin)


class ChildProfile(models.Model):
    AVATARS = ["🦊", "🐼", "🐯", "🐸", "🦄", "🐙", "🐧", "🦁", "🐨", "🐵", "🐳", "🦖"]
    COLORS = ["sun", "coral", "sky", "leaf", "grape", "teal", "orange", "pink"]

    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name="children")
    display_name = models.CharField(max_length=30)
    grade = models.CharField(max_length=1, choices=[(g, g) for g in GRADES])
    avatar = models.CharField(max_length=8, default="🦊")
    color = models.CharField(max_length=10, default="sky")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.display_name} ({self.parent.email})"
