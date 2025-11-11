from rest_framework import permissions

class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and hasattr(request.user, 'employee_profile') and request.user.employee_profile.role == 'admin')

class IsHR(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and hasattr(request.user, 'employee_profile') and request.user.employee_profile.role == 'hr')

class IsManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and hasattr(request.user, 'employee_profile') and request.user.employee_profile.role == 'manager')

class IsEmployee(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and hasattr(request.user, 'employee_profile') and request.user.employee_profile.role == 'employee')

class RoleBasedPermission(permissions.BasePermission):
    """
    Allows access based on user role and action.
    Expected attribute on view: allowed_roles = {action_name: [roles]}
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not hasattr(request.user, 'employee_profile'):
            return False

        role = request.user.employee_profile.role
        action = getattr(view, 'action', None)
        allowed_roles = getattr(view, 'allowed_roles', None)
        if allowed_roles is None:
            return False  # Deny if no role config

        if action is None:
            # fallback to default if any
            allowed = allowed_roles.get('default', [])
            return role in allowed

        allowed = allowed_roles.get(action, allowed_roles.get('default', []))
        return role in allowed
