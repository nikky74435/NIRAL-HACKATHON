"""Authentication routes: register, login, logout."""
from flask import Blueprint, request, jsonify, session, redirect, url_for
from flask_login import login_user, logout_user, current_user, login_required
from flask_bcrypt import Bcrypt

from ..models.database import db
from ..models.user import User, UserRole
from ..models.patient import Patient
from ..models.audit import AuditLog

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
bcrypt = Bcrypt()


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No data provided"}), 400

    required = ["email", "password", "first_name", "last_name"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"{field} is required"}), 400

    email = data["email"].strip().lower()
    mobile = data.get("mobile", "").strip() or None

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    if mobile and User.query.filter_by(mobile=mobile).first():
        return jsonify({"error": "Mobile number already registered"}), 409

    password = data["password"]
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    hashed = bcrypt.generate_password_hash(password).decode("utf-8")

    user = User(
        email=email,
        mobile=mobile,
        password_hash=hashed,
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
        role=UserRole.PATIENT,
        is_active=True,
        is_verified=True,  # auto-verify for demo
        email_verified=True,
    )
    db.session.add(user)
    db.session.flush()  # get user.id

    # Create patient profile
    patient = Patient(user_id=user.id)
    db.session.add(patient)
    db.session.commit()

    # Log
    log = AuditLog(user_id=user.id, action="user_registered",
                   resource_type="user", resource_id=user.id,
                   ip_address=request.remote_addr)
    db.session.add(log)
    db.session.commit()

    login_user(user, remember=True)

    return jsonify({
        "success": True,
        "message": "Registration successful",
        "user": user.to_dict()
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No data provided"}), 400

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()

    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.is_active:
        return jsonify({"error": "Account is deactivated. Please contact support."}), 403

    from datetime import datetime, timezone
    user.last_login = datetime.now(timezone.utc)
    db.session.commit()

    remember = data.get("remember", False)
    login_user(user, remember=remember)

    log = AuditLog(user_id=user.id, action="user_login",
                   resource_type="user", resource_id=user.id,
                   ip_address=request.remote_addr)
    db.session.add(log)
    db.session.commit()

    # Redirect based on role
    redirects = {
        UserRole.PATIENT: "/patient/dashboard",
        UserRole.DOCTOR: "/doctor/dashboard",
        UserRole.HOSPITAL_ADMIN: "/admin/dashboard",
        UserRole.SUPER_ADMIN: "/superadmin/dashboard",
    }

    return jsonify({
        "success": True,
        "message": "Login successful",
        "user": user.to_dict(),
        "redirect": redirects.get(user.role, "/")
    })


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    user_id = current_user.id
    logout_user()
    log = AuditLog(user_id=user_id, action="user_logout",
                   resource_type="user", resource_id=user_id,
                   ip_address=request.remote_addr)
    db.session.add(log)
    db.session.commit()
    return jsonify({"success": True, "message": "Logged out successfully"})


@auth_bp.route("/me", methods=["GET"])
def me():
    if "csrf_token" not in session:
        import secrets
        session["csrf_token"] = secrets.token_urlsafe(32)
    if current_user.is_authenticated:
        return jsonify({
            "authenticated": True,
            "user": current_user.to_dict(),
            "csrf_token": session["csrf_token"],
        })
    return jsonify({"authenticated": False, "csrf_token": session["csrf_token"]})


@auth_bp.route("/change-password", methods=["POST"])
@login_required
def change_password():
    data = request.get_json(silent=True) or {}
    old_pass = data.get("old_password", "")
    new_pass = data.get("new_password", "")

    if not bcrypt.check_password_hash(current_user.password_hash, old_pass):
        return jsonify({"error": "Current password is incorrect"}), 400

    if len(new_pass) < 6:
        return jsonify({"error": "New password must be at least 6 characters"}), 400

    current_user.password_hash = bcrypt.generate_password_hash(new_pass).decode("utf-8")
    db.session.commit()
    return jsonify({"success": True, "message": "Password updated"})
