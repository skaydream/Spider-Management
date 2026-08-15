from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit
from apps.tenants.models import Project
from apps.tenants.permissions import PROJECT_WRITE_ROLES, require_project_role, visible_projects

from .models import CrawlerRun, CrawlerScript
from .serializers import (
    CrawlerRunLogSerializer,
    CrawlerRunSerializer,
    CrawlerScriptCreateSerializer,
    CrawlerScriptDetailSerializer,
    CrawlerScriptSerializer,
    CrawlerScriptUpdateSerializer,
    CrawlerScriptVersionCreateSerializer,
    CrawlerScriptVersionSerializer,
)
from .services import (
    create_run_for_current_version,
    create_script_version,
    create_script_with_version,
    enqueue_crawler_run,
)

CrawlerScriptListResponse = inline_serializer(
    name="CrawlerScriptListResponse",
    fields={"results": CrawlerScriptSerializer(many=True)},
)
CrawlerRunListResponse = inline_serializer(
    name="CrawlerRunListResponse",
    fields={"results": CrawlerRunSerializer(many=True)},
)
CrawlerRunLogListResponse = inline_serializer(
    name="CrawlerRunLogListResponse",
    fields={"results": CrawlerRunLogSerializer(many=True)},
)


def visible_scripts(user):
    return CrawlerScript.objects.filter(project__in=visible_projects(user)).distinct()


def visible_runs(user):
    return CrawlerRun.objects.filter(project__in=visible_projects(user)).distinct()


class CrawlerScriptListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="crawler_script_list", responses=CrawlerScriptListResponse)
    def get(self, request):
        items = visible_scripts(request.user).select_related("project").prefetch_related("versions")
        project_id = request.query_params.get("project_id")
        if project_id:
            items = items.filter(project_id=project_id)
        return Response({"results": CrawlerScriptSerializer(items, many=True).data})

    @extend_schema(
        operation_id="crawler_script_create",
        request=CrawlerScriptCreateSerializer,
        responses={201: CrawlerScriptSerializer},
    )
    def post(self, request):
        serializer = CrawlerScriptCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = get_object_or_404(
            Project.objects.filter(pk=serializer.validated_data["project_id"]),
        )
        require_project_role(request.user, project, PROJECT_WRITE_ROLES)
        script, version = create_script_with_version(
            project=project,
            name=serializer.validated_data["name"],
            slug=serializer.validated_data["slug"],
            uploaded_file=serializer.validated_data["file"],
            note=serializer.validated_data.get("note", ""),
            uploaded_by=request.user,
        )
        record_audit(
            actor=request.user,
            action="crawler_script.created",
            organization=project.organization,
            project=project,
            target_type="crawler_script",
            target_id=str(script.id),
            metadata={"version_id": version.id},
            request_id=request.request_id,
        )
        return Response(CrawlerScriptSerializer(script).data, status=status.HTTP_201_CREATED)


class CrawlerScriptDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, user, script_id):
        return get_object_or_404(visible_scripts(user), pk=script_id)

    @extend_schema(operation_id="crawler_script_retrieve", responses=CrawlerScriptDetailSerializer)
    def get(self, request, script_id):
        script = self.get_object(request.user, script_id)
        return Response(CrawlerScriptDetailSerializer(script).data)

    @extend_schema(
        operation_id="crawler_script_update",
        request=CrawlerScriptUpdateSerializer,
        responses=CrawlerScriptSerializer,
    )
    def patch(self, request, script_id):
        script = self.get_object(request.user, script_id)
        require_project_role(request.user, script.project, PROJECT_WRITE_ROLES)
        serializer = CrawlerScriptUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(script, field, value)
        script.save(update_fields=[*serializer.validated_data.keys(), "updated_at"])
        return Response(CrawlerScriptSerializer(script).data)


class CrawlerScriptVersionCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="crawler_script_version_create",
        request=CrawlerScriptVersionCreateSerializer,
        responses={201: CrawlerScriptVersionSerializer},
    )
    def post(self, request, script_id):
        script = get_object_or_404(visible_scripts(request.user), pk=script_id)
        require_project_role(request.user, script.project, PROJECT_WRITE_ROLES)
        serializer = CrawlerScriptVersionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        version = create_script_version(
            script=script,
            uploaded_file=serializer.validated_data["file"],
            note=serializer.validated_data.get("note", ""),
            uploaded_by=request.user,
        )
        record_audit(
            actor=request.user,
            action="crawler_script.version_created",
            organization=script.project.organization,
            project=script.project,
            target_type="crawler_script_version",
            target_id=str(version.id),
            metadata={"script_id": script.id},
            request_id=request.request_id,
        )
        return Response(
            CrawlerScriptVersionSerializer(version).data,
            status=status.HTTP_201_CREATED,
        )


class CrawlerScriptRunCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="crawler_run_create",
        request=None,
        responses={201: CrawlerRunSerializer},
    )
    def post(self, request, script_id):
        script = get_object_or_404(visible_scripts(request.user), pk=script_id)
        require_project_role(request.user, script.project, PROJECT_WRITE_ROLES)
        run = create_run_for_current_version(script=script, created_by=request.user)
        enqueue_crawler_run(run.id)
        record_audit(
            actor=request.user,
            action="crawler_run.created",
            organization=script.project.organization,
            project=script.project,
            target_type="crawler_run",
            target_id=str(run.id),
            metadata={"script_id": script.id, "script_version_id": run.script_version_id},
            request_id=request.request_id,
        )
        return Response(CrawlerRunSerializer(run).data, status=status.HTTP_201_CREATED)


class CrawlerRunListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="crawler_run_list", responses=CrawlerRunListResponse)
    def get(self, request):
        items = visible_runs(request.user).select_related("project", "script", "script_version")
        project_id = request.query_params.get("project_id")
        if project_id:
            items = items.filter(project_id=project_id)
        return Response({"results": CrawlerRunSerializer(items, many=True).data})


class CrawlerRunDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, user, run_id):
        return get_object_or_404(visible_runs(user), pk=run_id)

    @extend_schema(operation_id="crawler_run_retrieve", responses=CrawlerRunSerializer)
    def get(self, request, run_id):
        run = self.get_object(request.user, run_id)
        return Response(CrawlerRunSerializer(run).data)


class CrawlerRunLogListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="crawler_run_log_list", responses=CrawlerRunLogListResponse)
    def get(self, request, run_id):
        run = get_object_or_404(visible_runs(request.user), pk=run_id)
        logs = run.logs.all()
        after_id = request.query_params.get("after_id")
        if after_id:
            logs = logs.filter(id__gt=after_id)
        return Response({"results": CrawlerRunLogSerializer(logs, many=True).data})


class CrawlerRunCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="crawler_run_cancel",
        request=None,
        responses=CrawlerRunSerializer,
    )
    def post(self, request, run_id):
        run = get_object_or_404(visible_runs(request.user), pk=run_id)
        require_project_role(request.user, run.project, PROJECT_WRITE_ROLES)
        if run.status in {run.Status.PENDING, run.Status.RUNNING}:
            run.status = run.Status.CANCELED
            run.progress = min(run.progress, 99)
            run.save(update_fields=["status", "progress", "updated_at"])
        return Response(CrawlerRunSerializer(run).data)
