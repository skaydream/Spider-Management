import pytest
from django.db import IntegrityError

from apps.accounts.models import User
from apps.tenants.models import OrganizationMembership
from apps.tenants.services import create_organization


@pytest.mark.django_db
def test_create_organization_adds_owner_membership():
    user = User.objects.create_user(email="owner@example.com")
    organization = create_organization(owner=user, name="Acme", slug="acme")
    membership = OrganizationMembership.objects.get(organization=organization, user=user)
    assert membership.role == OrganizationMembership.Role.OWNER


@pytest.mark.django_db(transaction=True)
def test_organization_slug_is_unique():
    first = User.objects.create_user(email="first@example.com")
    second = User.objects.create_user(email="second@example.com")
    create_organization(owner=first, name="Acme", slug="acme")
    with pytest.raises(IntegrityError):
        create_organization(owner=second, name="Acme 2", slug="acme")
