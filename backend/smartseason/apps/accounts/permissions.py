from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Allow access only to users with the admin role."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_admin
        )


class IsAgentRole(BasePermission):
    """Allow access only to users with the agent role."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_agent
        )


class IsAdminOrReadOwn(BasePermission):
    """
    Admin: full access to any object.
    Agent: read-only access to their own assigned fields only.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.is_admin:
            return True
        # Agents may only read their own assigned fields
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return getattr(obj, "assigned_to_id", None) == request.user.pk
        return False
