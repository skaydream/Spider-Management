import pytest

from apps.accounts.models import User
from apps.crawlers.models import (
    CrawlerRun,
    CrawlerRunLog,
    CrawlerScript,
    CrawlerScriptVersion,
)
from apps.tenants.models import Project
from apps.tenants.services import create_organization


def create_script_with_current_version(owner):
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    script = CrawlerScript.objects.create(project=project, name="商品列表", slug="product-list")
    version = CrawlerScriptVersion.objects.create(
        script=script,
        version_number=1,
        original_filename="product.py",
        file="crawler-scripts/product.py",
        sha256="0" * 64,
        size=12,
        is_current=True,
        uploaded_by=owner,
    )
    return project, script, version


@pytest.mark.django_db
def test_project_owner_can_create_run_for_current_script_version(client, monkeypatch):
    owner = User.objects.create_user(email="owner@example.com")
    project, script, version = create_script_with_current_version(owner)
    enqueued_run_ids = []
    monkeypatch.setattr("apps.crawlers.views.enqueue_crawler_run", enqueued_run_ids.append)
    client.force_login(owner)

    response = client.post(f"/api/v1/scripts/{script.id}/runs")

    assert response.status_code == 201
    body = response.json()
    assert body["project_id"] == project.id
    assert body["script_id"] == script.id
    assert body["script_version_id"] == version.id
    assert body["status"] == "pending"
    assert body["progress"] == 0
    assert enqueued_run_ids == [body["id"]]


@pytest.mark.django_db
def test_create_run_rejects_script_without_current_version(client):
    owner = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    script = CrawlerScript.objects.create(project=project, name="商品列表", slug="product-list")
    client.force_login(owner)

    response = client.post(f"/api/v1/scripts/{script.id}/runs")

    assert response.status_code == 400
    assert response.json()["details"]["script"] == "脚本没有可运行的当前版本"


@pytest.mark.django_db
def test_user_can_list_visible_project_runs(client):
    owner = User.objects.create_user(email="owner@example.com")
    project, script, version = create_script_with_current_version(owner)
    run = CrawlerRun.objects.create(
        project=project,
        script=script,
        script_version=version,
        created_by=owner,
    )
    client.force_login(owner)

    response = client.get(f"/api/v1/runs?project_id={project.id}")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["results"]] == [run.id]


@pytest.mark.django_db
def test_user_cannot_list_runs_from_invisible_project(client):
    owner = User.objects.create_user(email="owner@example.com")
    outsider = User.objects.create_user(email="outsider@example.com")
    project, script, version = create_script_with_current_version(owner)
    CrawlerRun.objects.create(
        project=project,
        script=script,
        script_version=version,
        created_by=owner,
    )
    client.force_login(outsider)

    response = client.get(f"/api/v1/runs?project_id={project.id}")

    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.django_db
def test_run_logs_support_incremental_loading(client):
    owner = User.objects.create_user(email="owner@example.com")
    project, script, version = create_script_with_current_version(owner)
    run = CrawlerRun.objects.create(
        project=project,
        script=script,
        script_version=version,
        created_by=owner,
    )
    first = CrawlerRunLog.objects.create(run=run, sequence=1, level="info", message="开始")
    second = CrawlerRunLog.objects.create(run=run, sequence=2, level="info", message="进度 50")
    client.force_login(owner)

    response = client.get(f"/api/v1/runs/{run.id}/logs?after_id={first.id}")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["results"]] == [second.id]


@pytest.mark.django_db
def test_cancel_run_marks_pending_run_as_canceled(client):
    owner = User.objects.create_user(email="owner@example.com")
    project, script, version = create_script_with_current_version(owner)
    run = CrawlerRun.objects.create(
        project=project,
        script=script,
        script_version=version,
        created_by=owner,
    )
    client.force_login(owner)

    response = client.post(f"/api/v1/runs/{run.id}/cancel")

    assert response.status_code == 200
    run.refresh_from_db()
    assert run.status == CrawlerRun.Status.CANCELED
    assert response.json()["status"] == "canceled"
