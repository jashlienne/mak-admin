from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffMember(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_staff)


class IsOwnerOrReadOnly(BasePermission):
    message = "Only the creator or a superuser can change this event."

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or obj.can_be_changed_by(request.user)
