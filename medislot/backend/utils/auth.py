"""Authentication utilities."""
from functools import wraps
from flask import jsonify, session, g
from flask_login import current_user

from ..models.user import UserRole


def role_required(*roles):
    """Decorator to restrict access to specific roles."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({"error": "Authentication required"}), 401
            if current_user.role not in roles:
                return jsonify({"error": "Insufficient permissions"}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def patient_required(f):
    return role_required(UserRole.PATIENT)(f)


def doctor_required(f):
    return role_required(UserRole.DOCTOR)(f)


def hospital_admin_required(f):
    return role_required(UserRole.HOSPITAL_ADMIN, UserRole.SUPER_ADMIN)(f)


def super_admin_required(f):
    return role_required(UserRole.SUPER_ADMIN)(f)


def api_login_required(f):
    """For API endpoints that return JSON."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"error": "Authentication required", "redirect": "/login"}), 401
        return f(*args, **kwargs)
    return decorated
