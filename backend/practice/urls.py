from django.urls import path

from . import views

urlpatterns = [
    path("skills", views.skill_list, name="skill-list"),
    path("worksheets", views.worksheet_create, name="worksheet-create"),
    path("worksheets/<str:pk>", views.worksheet_detail, name="worksheet-detail"),
    path("worksheets/<str:pk>/start", views.worksheet_start, name="worksheet-start"),
    path("worksheets/<str:pk>/submit", views.worksheet_submit, name="worksheet-submit"),
    path("worksheets/<str:pk>/retry", views.worksheet_retry, name="worksheet-retry"),
    path("worksheets/<str:pk>/print", views.worksheet_print, name="worksheet-print"),
    path("bundles", views.bundle_list, name="bundle-list"),
    path("bundles/<str:bundle_id>", views.bundle_detail, name="bundle-detail"),
]
