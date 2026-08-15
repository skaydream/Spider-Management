import pytest

from apps.accounts.models import User
from apps.audit.models import AuditEvent
from apps.tenants.models import Project, ProjectMembership
from apps.tenants.services import create_organization


@pytest.mark.django_db
def test_user_cannot_list_another_organizations_projects(client):
    owner = User.objects.create_user(email="owner@example.com")
    outsider = User.objects.create_user(email="outsider@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    Project.objects.create(organization=organization, name="Private", slug="private")
    client.force_login(outsider)

    response = client.get(f"/api/v1/projects?organization_id={organization.id}")

    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.django_db
def test_organization_owner_can_create_project(client):
    owner = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    client.force_login(owner)

    response = client.post(
        "/api/v1/projects",
        {"organization_id": organization.id, "name": "Crawler", "slug": "crawler"},
        content_type="application/json",
    )

    assert response.status_code == 201
    assert response.json()["organization_id"] == organization.id
    event = AuditEvent.objects.get(action="project.created")
    assert event.project_id == response.json()["id"]


@pytest.mark.django_db
def test_create_organization_is_audited(client):
    user = User.objects.create_user(email="owner@example.com")
    client.force_login(user)

    response = client.post(
        "/api/v1/organizations",
        {"name": "Acme", "slug": "acme"},
        content_type="application/json",
        HTTP_X_REQUEST_ID="org-request",
    )

    assert response.status_code == 201
    event = AuditEvent.objects.get(action="organization.created")
    assert event.organization_id == response.json()["id"]
    assert event.request_id == "org-request"


@pytest.mark.django_db
def test_project_member_can_list_own_project(client):
    owner = User.objects.create_user(email="owner@example.com")
    developer = User.objects.create_user(email="developer@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    ProjectMembership.objects.create(
        project=project,
        user=developer,
        role=ProjectMembership.Role.DEVELOPER,
    )
    client.force_login(developer)

    response = client.get(f"/api/v1/projects?organization_id={organization.id}")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["results"]] == [project.id]


@pytest.mark.django_db
def test_outsider_cannot_create_project(client):
    owner = User.objects.create_user(email="owner@example.com")
    outsider = User.objects.create_user(email="outsider@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    client.force_login(outsider)

    response = client.post(
        "/api/v1/projects",
        {"organization_id": organization.id, "name": "Denied", "slug": "denied"},
        content_type="application/json",
    )

    assert response.status_code == 404
