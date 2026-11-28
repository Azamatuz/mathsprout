from django.urls import path

from . import views

urlpatterns = [
    path("billing/config", views.config, name="billing-config"),
    path("billing/checkout", views.checkout, name="billing-checkout"),
    path("billing/portal", views.portal, name="billing-portal"),
    path("billing/webhook", views.webhook, name="billing-webhook"),
]
