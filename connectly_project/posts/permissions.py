from rest_framework import permissions


def user_is_admin(user):
    """Admin: superuser/staff or profile.role == admin."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.role == "admin")


class IsAdmin(permissions.BasePermission):
    """Only admin role (or Django superuser/staff) may perform the action."""

    def has_permission(self, request, view):
        return user_is_admin(request.user)


class IsPostAuthorOrAdmin(permissions.BasePermission):
    """Write access: post author or admin."""

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if user_is_admin(request.user):
            return True
        return getattr(obj, "author_id", None) == request.user.id


class IsPostAuthor(permissions.BasePermission):
    """Object-level: only the post author (used where author-only is intended)."""

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        return getattr(obj, "author_id", None) == request.user.id
