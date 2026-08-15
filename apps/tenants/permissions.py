from django.db.models import Q
from django.http import Http404

from .models import Project, ProjectMembership


def visible_projects(user):
    if not user.is_authenticated:
        return Project.objects.none()
    return Project.objects.filter(
        Q(organization__memberships__user=user) | Q(memberships__user=user)
    ).distinct()


def require_project_role(user, project, allowed_roles):
    if project.organization.memberships.filter(user=user).exists():
        return
    if not project.memberships.filter(user=user, role__in=allowed_roles).exists():
        raise Http404


def user_can_access_project(user, project):
    return visible_projects(user).filter(pk=project.pk).exists()


PROJECT_WRITE_ROLES = {
    ProjectMembership.Role.ADMIN,
    ProjectMembership.Role.DEVELOPER,
}

