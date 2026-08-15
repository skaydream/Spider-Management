import os
import re
import subprocess
import sys
from pathlib import Path

from django.db import transaction
from django.utils import timezone

from .models import CrawlerRun, CrawlerRunLog
from .services import append_run_log

PROGRESS_PATTERN = re.compile(r"^SPIDER_PROGRESS:(\d{1,3})$")


def parse_progress_line(line):
    match = PROGRESS_PATTERN.match(line.strip())
    if not match:
        return None
    value = int(match.group(1))
    if 0 <= value <= 100:
        return value
    return None


def update_run_progress(run, progress):
    run.progress = max(run.progress, progress)
    run.save(update_fields=["progress", "updated_at"])


def finish_run(run, *, status, error_message=""):
    run.status = status
    run.error_message = error_message
    run.finished_at = timezone.now()
    if status == CrawlerRun.Status.SUCCESS:
        run.progress = 100
    run.save(update_fields=["status", "error_message", "finished_at", "progress", "updated_at"])


def run_crawler_script(run_id, *, timeout_seconds=1800):
    with transaction.atomic():
        run = CrawlerRun.objects.select_for_update().select_related("script_version").get(pk=run_id)
        if run.status == CrawlerRun.Status.CANCELED:
            return
        run.status = CrawlerRun.Status.RUNNING
        run.started_at = timezone.now()
        run.save(update_fields=["status", "started_at", "updated_at"])

    script_path = Path(run.script_version.file.path)
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    process = subprocess.Popen(
        [sys.executable, str(script_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )

    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        process.kill()
        stdout, stderr = process.communicate()
        _record_output(run, stdout, CrawlerRunLog.Level.INFO)
        _record_output(run, stderr, CrawlerRunLog.Level.ERROR)
        finish_run(run, status=CrawlerRun.Status.FAILED, error_message="任务执行超时")
        return

    _record_output(run, stdout, CrawlerRunLog.Level.INFO)
    _record_output(run, stderr, CrawlerRunLog.Level.ERROR)

    if process.returncode == 0:
        finish_run(run, status=CrawlerRun.Status.SUCCESS)
        return

    finish_run(
        run,
        status=CrawlerRun.Status.FAILED,
        error_message=f"脚本退出码 {process.returncode}",
    )


def _record_output(run, output, level):
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        append_run_log(run=run, level=level, message=line)
        progress = parse_progress_line(line)
        if progress is not None:
            update_run_progress(run, progress)
