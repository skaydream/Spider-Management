from django.db import transaction

from .models import Organization, OrganizationMembership


@transaction.atomic
def create_organization(*, owner, name: str, slug: str) -> Organization:
    organization = Organization.objects.create(name=name, slug=slug)
    OrganizationMembership.objects.create(
        organization=organization,
        user=owner,
        role=OrganizationMembership.Role.OWNER,
    )
    return organization

