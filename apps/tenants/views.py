from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit

from .models import Organization, Project
from .permissions import visible_projects
from .serializers import OrganizationSerializer, ProjectSerializer
from .services import create_organization

OrganizationListResponse = inline_serializer(
    name="OrganizationListResponse",
    fields={"results": OrganizationSerializer(many=True)},
)
ProjectListResponse = inline_serializer(
    name="ProjectListResponse",
    fields={"results": ProjectSerializer(many=True)},
)


class OrganizationListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=OrganizationListResponse)
    def get(self, request):
        items = Organization.objects.filter(memberships__user=request.user).distinct()
        return Response({"results": OrganizationSerializer(items, many=True).data})

    @extend_schema(request=OrganizationSerializer, responses={201: OrganizationSerializer})
    def post(self, request):
        serializer = OrganizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = create_organization(owner=request.user, **serializer.validated_data)
        record_audit(
            actor=request.user,
            action="organization.created",
            organization=item,
            target_type="organization",
            target_id=str(item.id),
            metadata={},
            request_id=request.request_id,
        )
        return Response(OrganizationSerializer(item).data, status=status.HTTP_201_CREATED)


class ProjectListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=ProjectListResponse)
    def get(self, request):
        items = visible_projects(request.user)
        organization_id = request.query_params.get("organization_id")
        if organization_id:
            items = items.filter(organization_id=organization_id)
        return Response({"results": ProjectSerializer(items, many=True).data})

    @extend_schema(request=ProjectSerializer, responses={201: ProjectSerializer})
    def post(self, request):
        organization = get_object_or_404(
            Organization.objects.filter(memberships__user=request.user),
            pk=request.data.get("organization_id"),
        )
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = Project.objects.create(organization=organization, **serializer.validated_data)
        record_audit(
            actor=request.user,
            action="project.created",
            organization=organization,
            project=item,
            target_type="project",
            target_id=str(item.id),
            metadata={},
            request_id=request.request_id,
        )
        return Response(ProjectSerializer(item).data, status=status.HTTP_201_CREATED)
