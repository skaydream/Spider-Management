from rest_framework import serializers

from .models import Organization, Project


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ["id", "name", "slug"]
        read_only_fields = ["id"]


class ProjectSerializer(serializers.ModelSerializer):
    organization_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = ["id", "organization_id", "name", "slug"]
        read_only_fields = ["id", "organization_id"]

