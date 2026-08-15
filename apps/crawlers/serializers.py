from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import CrawlerRun, CrawlerRunLog, CrawlerScript, CrawlerScriptVersion


class CrawlerScriptVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CrawlerScriptVersion
        fields = [
            "id",
            "version_number",
            "original_filename",
            "sha256",
            "size",
            "note",
            "is_current",
            "created_at",
        ]
        read_only_fields = fields


class CrawlerScriptSerializer(serializers.ModelSerializer):
    project_id = serializers.IntegerField(read_only=True)
    current_version = serializers.SerializerMethodField()

    class Meta:
        model = CrawlerScript
        fields = ["id", "project_id", "name", "slug", "is_active", "current_version"]
        read_only_fields = ["id", "project_id", "current_version"]

    @extend_schema_field(CrawlerScriptVersionSerializer(allow_null=True))
    def get_current_version(self, obj):
        version = obj.versions.filter(is_current=True).first()
        if not version:
            return None
        return CrawlerScriptVersionSerializer(version).data


class CrawlerScriptDetailSerializer(CrawlerScriptSerializer):
    versions = CrawlerScriptVersionSerializer(many=True, read_only=True)

    class Meta(CrawlerScriptSerializer.Meta):
        fields = [*CrawlerScriptSerializer.Meta.fields, "versions"]


class CrawlerScriptCreateSerializer(serializers.Serializer):
    project_id = serializers.IntegerField()
    name = serializers.CharField(max_length=120)
    slug = serializers.SlugField(max_length=80)
    file = serializers.FileField()
    note = serializers.CharField(max_length=255, required=False, allow_blank=True)


class CrawlerScriptUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, required=False)
    is_active = serializers.BooleanField(required=False)


class CrawlerScriptVersionCreateSerializer(serializers.Serializer):
    file = serializers.FileField()
    note = serializers.CharField(max_length=255, required=False, allow_blank=True)


class CrawlerRunSerializer(serializers.ModelSerializer):
    project_id = serializers.IntegerField(read_only=True)
    script_id = serializers.IntegerField(read_only=True)
    script_version_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = CrawlerRun
        fields = [
            "id",
            "project_id",
            "script_id",
            "script_version_id",
            "status",
            "progress",
            "error_message",
            "started_at",
            "finished_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class CrawlerRunLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = CrawlerRunLog
        fields = ["id", "sequence", "level", "message", "created_at"]
        read_only_fields = fields
