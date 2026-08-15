import pytest
from django.core.files.base import ContentFile

from apps.accounts.models import User
from apps.crawlers.models import CrawlerRun, CrawlerScript, CrawlerScriptVersion
from apps.crawlers.runner import parse_progress_line, run_crawler_script
from apps.tenants.models import Project
from apps.tenants.services import create_organization


def create_run_with_script_file(owner, script_content):
    organization = create_organization(owner=owner, name="Acme", slug="acme")
    project = Project.objects.create(organization=organization, name="Crawler", slug="crawler")
    script = CrawlerScript.objects.create(project=project, name="商品列表", slug="product-list")
    version = CrawlerScriptVersion.objects.create(
        script=script,
        version_number=1,
        original_filename="product.py",
        sha256="0" * 64,
        size=len(script_content),
        is_current=True,
        uploaded_by=owner,
    )
    version.file.save("product.py", ContentFile(script_content.encode("utf-8")))
    return CrawlerRun.objects.create(
        project=project,
        script=script,
        script_version=version,
        created_by=owner,
    )


def test_parse_progress_line_accepts_valid_progress():
    assert parse_progress_line("SPIDER_PROGRESS:50") == 50
    assert parse_progress_line("SPIDER_PROGRESS:100") == 100


def test_parse_progress_line_ignores_invalid_progress():
    assert parse_progress_line("hello") is None
    assert parse_progress_line("SPIDER_PROGRESS:abc") is None
    assert parse_progress_line("SPIDER_PROGRESS:101") is None


@pytest.mark.django_db
def test_run_crawler_script_records_progress_and_logs(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    owner = User.objects.create_user(email="owner@example.com")
    run = create_run_with_script_file(
        owner,
        "print('开始采集')\nprint('SPIDER_PROGRESS:40')\nprint('SPIDER_PROGRESS:100')\n",
    )

    run_crawler_script(run.id, timeout_seconds=10)

    run.refresh_from_db()
    assert run.status == CrawlerRun.Status.SUCCESS
    assert run.progress == 100
    assert run.started_at is not None
    assert run.finished_at is not None
    assert list(run.logs.values_list("level", "message")) == [
        ("info", "开始采集"),
        ("info", "SPIDER_PROGRESS:40"),
        ("info", "SPIDER_PROGRESS:100"),
    ]


@pytest.mark.django_db
def test_run_crawler_script_marks_failure_and_stderr(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    owner = User.objects.create_user(email="owner@example.com")
    run = create_run_with_script_file(
        owner,
        "import sys\nprint('出错了', file=sys.stderr)\nraise SystemExit(3)\n",
    )

    run_crawler_script(run.id, timeout_seconds=10)

    run.refresh_from_db()
    assert run.status == CrawlerRun.Status.FAILED
    assert run.progress < 100
    assert "退出码 3" in run.error_message
    assert ("error", "出错了") in list(run.logs.values_list("level", "message"))


@pytest.mark.django_db
def test_run_crawler_script_respects_canceled_run(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    owner = User.objects.create_user(email="owner@example.com")
    run = create_run_with_script_file(owner, "print('should not run')\n")
    run.status = CrawlerRun.Status.CANCELED
    run.save(update_fields=["status", "updated_at"])

    run_crawler_script(run.id, timeout_seconds=10)

    assert not run.logs.exists()
