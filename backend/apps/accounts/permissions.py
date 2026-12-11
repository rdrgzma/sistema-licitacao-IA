from rest_framework.permissions import BasePermission

from .models import Role


class IsAdmin(BasePermission):
    """Apenas papel Admin."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == Role.ADMIN)


class IsDiretoria(BasePermission):
    """Diretoria ou Admin."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.is_diretoria)
