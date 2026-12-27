from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdminOrReadOnly(BasePermission):
    """Any logged-in user can read. Only role 'admin' can add, change or delete."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role == 'admin'


class IsStudent(BasePermission):
    message = 'Only students can do this.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == 'student')


class IsSupervisor(BasePermission):
    message = 'Only supervisors can do this.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and request.user.role == 'supervisor')


class IsStudentOrReadOnly(BasePermission):
    """Any logged-in user can read. Only students can submit."""
    message = 'Only students can submit a project.'

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role == 'student'