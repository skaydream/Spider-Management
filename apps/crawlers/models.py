from django.conf import settings
from django.db import models

from apps.tenants.models import Project, TimeStampedModel


class CrawlerScript(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="crawler_scripts")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(fields=["project", "slug"], name="uniq_project_script_slug")
        ]

    def __str__(self):
        return self.name


def crawler_script_upload_path(instance, filename):
    return (
        f"crawler-scripts/project-{instance.script.project_id}/"
        f"script-{instance.script_id}/{filename}"
    )


class CrawlerScriptVersion(models.Model):
    script = models.ForeignKey(CrawlerScript, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    original_filename = models.CharField(max_length=255)
    file = models.FileField(upload_to=crawler_script_upload_path)
    sha256 = models.CharField(max_length=64)
    size = models.PositiveIntegerField()
    note = models.CharField(max_length=255, blank=True)
    is_current = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="uploaded_crawler_script_versions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(fields=["script", "version_number"], name="uniq_script_version")
        ]

    def __str__(self):
        return f"{self.script.name} v{self.version_number}"


class CrawlerRun(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "等待中"
        RUNNING = "running", "运行中"
        SUCCESS = "success", "成功"
        FAILED = "failed", "失败"
        CANCELED = "canceled", "已取消"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="crawler_runs")
    script = models.ForeignKey(CrawlerScript, on_delete=models.CASCADE, related_name="runs")
    script_version = models.ForeignKey(
        CrawlerScriptVersion,
        on_delete=models.PROTECT,
        related_name="runs",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    progress = models.PositiveSmallIntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_crawler_runs",
    )

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.script.name} run {self.id}"


class CrawlerRunLog(models.Model):
    class Level(models.TextChoices):
        INFO = "info", "信息"
        WARNING = "warning", "警告"
        ERROR = "error", "错误"

    run = models.ForeignKey(CrawlerRun, on_delete=models.CASCADE, related_name="logs")
    sequence = models.PositiveIntegerField()
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.INFO)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sequence", "id"]
        constraints = [
            models.UniqueConstraint(fields=["run", "sequence"], name="uniq_run_log_sequence")
        ]

    def __str__(self):
        return f"{self.run_id}#{self.sequence}"
