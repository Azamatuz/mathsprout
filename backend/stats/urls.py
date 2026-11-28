from django.urls import path

from . import views

urlpatterns = [
    path("children/<int:pk>/stats", views.child_stats, name="child-stats"),
]
