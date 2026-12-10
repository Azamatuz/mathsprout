from django.contrib import admin
from django.urls import include, path, re_path

from seo import views as seo

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health", seo.health, name="health"),
    path("api/version", seo.version, name="version"),
    path("api/", include("accounts.urls")),
    path("api/", include("practice.urls")),
    path("api/", include("stats.urls")),
    path("api/", include("billing.urls")),
    # public pages for search engines
    path("free-math-worksheets/", seo.library, name="seo-library"),
    path("free-math-worksheets/<slug:grade_slug>/", seo.grade_page, name="seo-grade"),
    path("free-math-worksheets/<slug:grade_slug>/<slug:skill_slug_>/", seo.skill_page, name="seo-skill"),
    path("sitemap.xml", seo.sitemap, name="sitemap"),
    path("robots.txt", seo.robots, name="robots"),
    # everything else is the Vue app (built files are served by WhiteNoise)
    re_path(r"^(?!api/|admin/|static/)(?P<path>.*)$", seo.spa_index, name="spa"),
]
