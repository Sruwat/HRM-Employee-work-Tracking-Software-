from rest_framework import permissions


class IsManagerHR(permissions.BasePermission):
    """
    Custom permission to allow only managers/HR (staff users) to access certain views.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_staff


class IsEmployeeSelfOrManagerHR(permissions.BasePermission):
    """
    Custom permission for Attendance records:
    - Managers/HR (staff users) can perform any action (list, retrieve, update, delete) on any record.
    - Employees (non-staff users) can only retrieve their own records.
    - Employees cannot update or delete records via the ModelViewSet.
    """
    def has_permission(self, request, view):
        # Allow authenticated users in general, object permissions will refine
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Staff users can view/edit/delete any attendance record
        if request.user and request.user.is_staff:
            return True
        
        # Non-staff users can only retrieve (SAFE_METHODS) their own attendance records
        if request.method in permissions.SAFE_METHODS: # GET, HEAD, OPTIONS
            return obj.employee == request.user
        
        # For other methods (PUT, PATCH, DELETE), explicitly deny for non-staff
        return False
