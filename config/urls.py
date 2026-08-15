from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView

from apps.common.views import ApiNotFoundView, LivenessView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("schema", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/health/live", LivenessView.as_view(), name="health-live"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.tenants.urls")),
    path("api/v1/", include("apps.crawlers.urls")),
    path("api/v1/<path:path>", ApiNotFoundView.as_view(), name="api-not-found"),
]
