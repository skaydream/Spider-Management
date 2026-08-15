import hashlib

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from apps.accounts.models import User
from apps.crawlers.models import CrawlerScript, CrawlerScriptVersion
from apps.tenants.models import Project
from apps.tenants.services import create_organization


def python_file(name="demo.py", content=b"print('ok')\n"):
    return SimpleUploadedFile(name, content, content_type="text/x-python")


@pytest.mark.django_db
@override_settings(MEDIA_ROOT="artifacts/test-media")
def test_project_owner_can_create_crawler_script(client):
    owner = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    client.force_login(owner)

    response = client.post(
        "/api/v1/scripts",
        {
            "project_id": project.id,
            "name": "商品列表",
            "slug": "product-list",
            "file": python_file(content=b"print('products')\n"),
            "note": "第一个可运行版本",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["project_id"] == project.id
    assert body["name"] == "商品列表"
    assert body["slug"] == "product-list"
    assert body["is_active"] is True
    assert body["current_version"]["version_number"] == 1
    assert body["current_version"]["original_filename"] == "demo.py"
    assert body["current_version"]["sha256"] == hashlib.sha256(b"print('products')\n").hexdigest()


@pytest.mark.django_db
def test_user_cannot_list_scripts_from_invisible_project(client):
    owner = User.objects.create_user(email="owner@example.com")
    outsider = User.objects.create_user(email="outsider@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    script = CrawlerScript.objects.create(project=project, name="Private", slug="private")
    CrawlerScriptVersion.objects.create(
        script=script,
        version_number=1,
        original_filename="private.py",
        file="crawler-scripts/private.py",
        sha256="0" * 64,
        size=12,
        is_current=True,
    )
    client.force_login(outsider)

    response = client.get(f"/api/v1/scripts?project_id={project.id}")

    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.django_db
@override_settings(MEDIA_ROOT="artifacts/test-media")
def test_upload_rejects_non_python_file(client):
    owner = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    client.force_login(owner)

    response = client.post(
        "/api/v1/scripts",
        {
            "project_id": project.id,
            "name": "错误格式",
            "slug": "bad-format",
            "file": SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain"),
        },
    )

    assert response.status_code == 400
    assert "file" in response.json()["details"]


@pytest.mark.django_db
@override_settings(MEDIA_ROOT="artifacts/test-media")
def test_uploading_script_version_updates_current_version(client):
    owner = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    script = CrawlerScript.objects.create(project=project, name="商品列表", slug="product-list")
    old_version = CrawlerScriptVersion.objects.create(
        script=script,
        version_number=1,
        original_filename="demo.py",
        file="crawler-scripts/demo.py",
        sha256="0" * 64,
        size=12,
        is_current=True,
    )
    client.force_login(owner)

    response = client.post(
        f"/api/v1/scripts/{script.id}/versions",
        {"file": python_file(name="demo_v2.py", content=b"print('v2')\n"), "note": "修复分页"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["version_number"] == 2
    assert body["original_filename"] == "demo_v2.py"
    assert body["is_current"] is True
    old_version.refresh_from_db()
    assert old_version.is_current is False
