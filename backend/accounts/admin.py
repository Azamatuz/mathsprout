from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ChildProfile, User


class ChildInline(admin.TabularInline):
    model = ChildProfile
    extra = 0
    fields = ("display_name", "grade", "avatar", "color", "created_at")
    readonly_fields = ("created_at",)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("-date_joined",)
    list_display = ("email", "country", "plan", "currency", "subscription_status", "date_joined", "is_staff")
    list_filter = ("plan", "country", "is_staff", "is_active")
    search_fields = ("email",)
    readonly_fields = ("date_joined", "last_login", "guardian_consent_at", "parent_pin")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Account", {"fields": ("country", "plan", "guardian_consent_at", "parent_pin")}),
        ("Billing", {"fields": ("stripe_customer_id", "stripe_subscription_id", "cancel_at_period_end", "currency",
                                "subscription_status", "current_period_end")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),)
    inlines = [ChildInline]


@admin.register(ChildProfile)
class ChildProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "grade", "parent", "created_at")
    list_filter = ("grade",)
    search_fields = ("display_name", "parent__email")
