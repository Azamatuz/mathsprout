from django.urls import path

from . import views

urlpatterns = [
    path("auth/me", views.me, name="me"),
    path("auth/signup", views.signup, name="signup"),
    path("auth/login", views.login_view, name="login"),
    path("auth/logout", views.logout_view, name="logout"),
    path("auth/password-reset", views.password_reset, name="password-reset"),
    path("auth/password-reset/confirm", views.password_reset_confirm, name="password-reset-confirm"),
    path("auth/lock", views.lock, name="lock"),
    path("auth/pin", views.pin, name="pin"),
    path("auth/pin/verify", views.pin_verify, name="pin-verify"),
    path("children", views.children, name="children"),
    path("children/<int:pk>", views.child_detail, name="child-detail"),
]
