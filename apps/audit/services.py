from .models import AuditEvent


def record_audit(
    *,
    actor,
    action,
    target_type,
    target_id,
    metadata,
    request_id,
    organization=None,
    project=None,
):
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        organization=organization,
        project=project,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata,
        request_id=request_id,
    )

