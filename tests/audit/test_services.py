import pytest

from apps.accounts.models import User
from apps.audit.models import AuditEvent
from apps.audit.services import record_audit


@pytest.mark.django_db
def test_record_audit_persists_request_context():
    actor = User.objects.create_user(email="owner@example.com")
    event = record_audit(
        actor=actor,
        action="auth.login",
        target_type="user",
        target_id=str(actor.id),
        metadata={"method": "session"},
        request_id="req-123",
    )
    assert AuditEvent.objects.get(id=event.id).request_id == "req-123"


@pytest.mark.django_db
def test_successful_login_creates_audit_event(client):
    user = User.objects.create_user(email="owner@example.com", password="strong-pass-123")
    response = client.post(
        "/api/v1/auth/login",
        {"email": user.email, "password": "strong-pass-123"},
        content_type="application/json",
        HTTP_X_REQUEST_ID="login-request",
    )
    assert response.status_code == 200
    event = AuditEvent.objects.get(action="auth.login")
    assert event.actor == user
    assert event.request_id == "login-request"
