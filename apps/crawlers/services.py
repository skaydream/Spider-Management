import hashlib
from pathlib import Path

from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from .models import CrawlerRun, CrawlerRunLog, CrawlerScript, CrawlerScriptVersion

DEFAULT_MAX_SCRIPT_UPLOAD_SIZE = 1024 * 1024


def validate_python_script_file(uploaded_file):
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix != ".py":
        raise serializers.ValidationError({"file": "仅支持上传 .py 脚本文件"})

    max_size = getattr(settings, "CRAWLER_SCRIPT_MAX_UPLOAD_SIZE", DEFAULT_MAX_SCRIPT_UPLOAD_SIZE)
    if uploaded_file.size > max_size:
        raise serializers.ValidationError({"file": "脚本文件不能超过 1MB"})


def calculate_sha256(uploaded_file):
    digest = hashlib.sha256()
    for chunk in uploaded_file.chunks():
        digest.update(chunk)
    uploaded_file.seek(0)
    return digest.hexdigest()


@transaction.atomic
def create_script_with_version(*, project, name, slug, uploaded_file, note="", uploaded_by=None):
    validate_python_script_file(uploaded_file)
    script = CrawlerScript.objects.create(project=project, name=name, slug=slug)
    version = create_script_version(
        script=script,
        uploaded_file=uploaded_file,
        note=note,
        uploaded_by=uploaded_by,
    )
    return script, version


@transaction.atomic
def create_script_version(*, script, uploaded_file, note="", uploaded_by=None):
    validate_python_script_file(uploaded_file)
    CrawlerScriptVersion.objects.filter(script=script, is_current=True).update(is_current=False)
    latest_version = (
        CrawlerScriptVersion.objects.filter(script=script)
        .order_by("-version_number")
        .values_list("version_number", flat=True)
        .first()
    )
    version = CrawlerScriptVersion.objects.create(
        script=script,
        version_number=(latest_version or 0) + 1,
        original_filename=uploaded_file.name,
        file=uploaded_file,
        sha256=calculate_sha256(uploaded_file),
        size=uploaded_file.size,
        note=note,
        is_current=True,
        uploaded_by=uploaded_by,
    )
    return version


def create_run_for_current_version(*, script, created_by=None):
    current_version = script.versions.filter(is_current=True).first()
    if not current_version:
        raise serializers.ValidationError({"script": "脚本没有可运行的当前版本"})

    return CrawlerRun.objects.create(
        project=script.project,
        script=script,
        script_version=current_version,
        created_by=created_by,
    )


def append_run_log(*, run, level, message):
    latest_sequence = (
        CrawlerRunLog.objects.filter(run=run)
        .order_by("-sequence")
        .values_list("sequence", flat=True)
        .first()
    )
    return CrawlerRunLog.objects.create(
        run=run,
        sequence=(latest_sequence or 0) + 1,
        level=level,
        message=message,
    )


def enqueue_crawler_run(run_id):
    # 延迟导入 Celery 任务，避免 Django 启动早期出现应用注册顺序问题。
    from .tasks import run_crawler_script_task

    return run_crawler_script_task.delay(run_id)
