from django.urls import path

from .views import (
    CrawlerRunCancelView,
    CrawlerRunDetailView,
    CrawlerRunListView,
    CrawlerRunLogListView,
    CrawlerScriptDetailView,
    CrawlerScriptListCreateView,
    CrawlerScriptRunCreateView,
    CrawlerScriptVersionCreateView,
)

urlpatterns = [
    path("scripts", CrawlerScriptListCreateView.as_view(), name="crawler-script-list"),
    path(
        "scripts/<int:script_id>",
        CrawlerScriptDetailView.as_view(),
        name="crawler-script-detail",
    ),
    path(
        "scripts/<int:script_id>/versions",
        CrawlerScriptVersionCreateView.as_view(),
        name="crawler-script-version-list",
    ),
    path(
        "scripts/<int:script_id>/runs",
        CrawlerScriptRunCreateView.as_view(),
        name="crawler-script-run-list",
    ),
    path("runs", CrawlerRunListView.as_view(), name="crawler-run-list"),
    path("runs/<int:run_id>", CrawlerRunDetailView.as_view(), name="crawler-run-detail"),
    path("runs/<int:run_id>/logs", CrawlerRunLogListView.as_view(), name="crawler-run-log-list"),
    path("runs/<int:run_id>/cancel", CrawlerRunCancelView.as_view(), name="crawler-run-cancel"),
]
