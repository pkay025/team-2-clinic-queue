"""
Audit middleware (NFR-05).

The Level 3 view in docs/architecture/architecture.md makes auditing a
cross-cutting concern rather than something each view remembers to call.
A view that forgets is a compliance gap, and "remember to log" does not
survive a deadline.

A view opts in by setting `audits_record = True` and, where it knows one,
`audit_reference`. Anything touching a patient record must set it.
"""

from django.utils.deprecation import MiddlewareMixin

from identity.models import AuditAction, AuditEntry


class AuditMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if not getattr(view_func, "audits_record", False):
            return None
        if not request.user.is_authenticated:
            return None

        reference = view_kwargs.get("reference") or view_kwargs.get("booking_reference") or ""
        AuditEntry.objects.create(
            actor=request.user,
            actor_role=request.user.role,
            action=getattr(view_func, "audit_action", AuditAction.VIEWED_RECORD),
            record_reference=reference,
        )
        return None


def audits(action=AuditAction.VIEWED_RECORD):
    """
    Decorator marking a view as touching a patient record.

        @audits(AuditAction.CHECKED_IN)
        def check_in(request, reference): ...
    """

    def decorator(view_func):
        view_func.audits_record = True
        view_func.audit_action = action
        return view_func

    return decorator
