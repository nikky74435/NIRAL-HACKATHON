"""Super administrator dashboard routes."""
from flask import Blueprint, request, jsonify
from flask_login import current_user
from datetime import date, timedelta

from ..models.database import db
from ..models.user import User, UserRole
from ..models.hospital import Hospital
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.patient import Patient
from ..models.appointment import Appointment, AppointmentStatus
from ..models.department import Department
from ..models.payment import Payment, PaymentStatus
from ..models.review import Review
from ..utils.auth import super_admin_required, api_login_required

superadmin_bp = Blueprint("superadmin", __name__, url_prefix="/api/superadmin")


def require_super_admin(f):
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"error": "Authentication required"}), 401
        if current_user.role != UserRole.SUPER_ADMIN:
            return jsonify({"error": "Super admin access required"}), 403
        return f(*args, **kwargs)

    return decorated


@superadmin_bp.route("/overview", methods=["GET"])
@require_super_admin
def overview():
    today = date.today()
    from ..models.appointment import AppointmentSlot

    total_patients = Patient.query.count()
    total_hospitals = Hospital.query.filter_by(is_active=True).count()
    total_doctors = Doctor.query.filter_by(is_active=True).count()
    total_depts = Department.query.filter_by(is_active=True).count()
    total_appointments = Appointment.query.count()
    today_appts = Appointment.query.join(AppointmentSlot).filter(
        AppointmentSlot.slot_date == today
    ).count()
    pending = Appointment.query.filter_by(status=AppointmentStatus.CONFIRMED).count()
    cancelled = Appointment.query.filter_by(status=AppointmentStatus.CANCELLED).count()
    completed = Appointment.query.filter_by(status=AppointmentStatus.COMPLETED).count()

    # Revenue
    from sqlalchemy import func
    paid_revenue = db.session.query(func.sum(Payment.amount)).filter_by(
        status=PaymentStatus.PAID
    ).scalar() or 0

    # Last 7 days appointments
    weekly = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        cnt = Appointment.query.join(AppointmentSlot).filter(
            AppointmentSlot.slot_date == d
        ).count()
        weekly.append({"date": d.isoformat(), "count": cnt})

    return jsonify({
        "stats": {
            "total_patients": total_patients,
            "total_hospitals": total_hospitals,
            "total_doctors": total_doctors,
            "total_departments": total_depts,
            "total_appointments": total_appointments,
            "today_appointments": today_appts,
            "pending_appointments": pending,
            "cancelled_appointments": cancelled,
            "completed_appointments": completed,
            "total_revenue": paid_revenue,
        },
        "weekly_appointments": weekly
    })


@superadmin_bp.route("/hospitals", methods=["GET"])
@require_super_admin
def list_hospitals():
    page = int(request.args.get("page", 1))
    per_page = 20
    q = Hospital.query.order_by(Hospital.created_at.desc())
    total = q.count()
    hospitals = q.offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "hospitals": [h.to_dict() for h in hospitals],
        "total": total,
        "page": page,
        "pages": (total + per_page - 1) // per_page
    })


@superadmin_bp.route("/hospitals/<int:hospital_id>/verify", methods=["POST"])
@require_super_admin
def verify_hospital(hospital_id):
    hospital = Hospital.query.get_or_404(hospital_id)
    hospital.is_verified = True
    db.session.commit()
    return jsonify({"success": True})


@superadmin_bp.route("/hospitals/<int:hospital_id>/toggle", methods=["POST"])
@require_super_admin
def toggle_hospital(hospital_id):
    hospital = Hospital.query.get_or_404(hospital_id)
    hospital.is_active = not hospital.is_active
    db.session.commit()
    return jsonify({"success": True, "is_active": hospital.is_active})


@superadmin_bp.route("/doctors", methods=["GET"])
@require_super_admin
def list_doctors():
    page = int(request.args.get("page", 1))
    per_page = 20
    q = Doctor.query.order_by(Doctor.created_at.desc())
    total = q.count()
    doctors = q.offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "doctors": [d.to_dict() for d in doctors],
        "total": total,
        "page": page,
    })


@superadmin_bp.route("/doctors/<int:doctor_id>/verify", methods=["POST"])
@require_super_admin
def verify_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.is_verified = True
    db.session.commit()
    return jsonify({"success": True})


@superadmin_bp.route("/users", methods=["GET"])
@require_super_admin
def list_users():
    role = request.args.get("role")
    page = int(request.args.get("page", 1))
    per_page = 20

    q = User.query
    if role:
        try:
            q = q.filter_by(role=UserRole(role))
        except ValueError:
            pass

    q = q.order_by(User.created_at.desc())
    total = q.count()
    users = q.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "users": [u.to_dict() for u in users],
        "total": total,
        "page": page,
    })


@superadmin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@require_super_admin
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        return jsonify({"error": "Cannot deactivate yourself"}), 400
    user.is_active = not user.is_active
    db.session.commit()
    return jsonify({"success": True, "is_active": user.is_active})


@superadmin_bp.route("/reviews", methods=["GET"])
@require_super_admin
def list_reviews():
    page = int(request.args.get("page", 1))
    per_page = 20
    q = Review.query.order_by(Review.created_at.desc())
    total = q.count()
    reviews = q.offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "reviews": [r.to_dict() for r in reviews],
        "total": total,
        "page": page,
    })


@superadmin_bp.route("/reviews/<int:review_id>/toggle", methods=["POST"])
@require_super_admin
def toggle_review(review_id):
    review = Review.query.get_or_404(review_id)
    review.is_approved = not review.is_approved
    db.session.commit()
    return jsonify({"success": True, "is_approved": review.is_approved})
