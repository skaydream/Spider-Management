from django.urls import path

from .views import OrganizationListCreateView, ProjectListCreateView

urlpatterns = [
    path("organizations", OrganizationListCreateView.as_view(), name="organization-list"),
    path("projects", ProjectListCreateView.as_view(), name="project-list"),
]

