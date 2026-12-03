"""Hospital administrator portal routes."""
from flask import Blueprint, request, jsonify
from flask_login import current_user
from datetime import date

from ..models.database import db
from ..models.hospital import Hospital
from ..models.department import Department
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.appointment import Appointment, AppointmentStatus, AppointmentStatusHistory
from ..models.schedule import DoctorSchedule
from ..models.queue import QueueToken
from ..models.user import UserRole
from ..utils.auth import api_login_required
from ..utils.helpers import slugify

hospital_admin_bp = Blueprint("hospital_admin", __name__, url_prefix="/api/hospital-admin")


def get_admin_hospital():
    """Get hospital managed by current admin user."""
    return Hospital.query.filter_by(admin_user_id=current_user.id, is_active=True).first()


def require_hospital_admin(f):
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({"error": "Authentication required"}), 401
        if current_user.role not in (UserRole.HOSPITAL_ADMIN, UserRole.SUPER_ADMIN):
            return jsonify({"error": "Insufficient permissions"}), 403
        return f(*args, **kwargs)

    return decorated


@hospital_admin_bp.route("/dashboard", methods=["GET"])
@require_hospital_admin
def dashboard():
    hospital = get_admin_hospital()
    if not hospital and current_user.role != UserRole.SUPER_ADMIN:
        return jsonify({"error": "No hospital assigned"}), 404

    if hospital:
        from ..models.appointment import AppointmentSlot
        today = date.today()

        total = Appointment.query.filter_by(hospital_id=hospital.id).count()
        today_count = Appointment.query.join(AppointmentSlot).filter(
            Appointment.hospital_id == hospital.id,
            AppointmentSlot.slot_date == today
        ).count()
        confirmed = Appointment.query.filter_by(
            hospital_id=hospital.id, status=AppointmentStatus.CONFIRMED
        ).count()
        completed = Appointment.query.filter_by(
            hospital_id=hospital.id, status=AppointmentStatus.COMPLETED
        ).count()
        cancelled = Appointment.query.filter_by(
            hospital_id=hospital.id, status=AppointmentStatus.CANCELLED
        ).count()
        doctor_count = DoctorHospitalAssignment.query.filter_by(
            hospital_id=hospital.id, is_active=True
        ).count()

        return jsonify({
            "hospital": hospital.to_dict(),
            "stats": {
                "total_appointments": total,
                "today_appointments": today_count,
                "confirmed": confirmed,
                "completed": completed,
                "cancelled": cancelled,
                "doctor_count": doctor_count,
            }
        })

    return jsonify({"message": "Super admin dashboard"})


@hospital_admin_bp.route("/appointments", methods=["GET"])
@require_hospital_admin
def list_appointments():
    hospital = get_admin_hospital()
    if not hospital:
        return jsonify({"error": "No hospital found"}), 404

    status_filter = request.args.get("status")
    date_filter = request.args.get("date")
    page = int(request.args.get("page", 1))
    per_page = 20

    from ..models.appointment import AppointmentSlot
    q = Appointment.query.join(AppointmentSlot).filter(
        Appointment.hospital_id == hospital.id
    )

    if status_filter:
        try:
            q = q.filter(Appointment.status == AppointmentStatus(status_filter))
        except ValueError:
            pass

    if date_filter:
        try:
            d = date.fromisoformat(date_filter)
            q = q.filter(AppointmentSlot.slot_date == d)
        except ValueError:
            pass

    q = q.order_by(AppointmentSlot.slot_date.desc(), AppointmentSlot.start_time)
    total = q.count()
    appointments = q.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "appointments": [a.to_dict() for a in appointments],
        "total": total,
        "page": page,
        "pages": (total + per_page - 1) // per_page
    })


@hospital_admin_bp.route("/appointments/<appointment_id>/status", methods=["PUT"])
@require_hospital_admin
def update_appointment_status(appointment_id):
    hospital = get_admin_hospital()
    if current_user.role != UserRole.SUPER_ADMIN and not hospital:
        return jsonify({"error": "No hospital assigned"}), 403
    appt = Appointment.query.filter_by(appointment_id=appointment_id).first()
    if not appt:
        return jsonify({"error": "Not found"}), 404
    if current_user.role != UserRole.SUPER_ADMIN and appt.hospital_id != hospital.id:
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    reason = data.get("reason", "")

    old_status = appt.status.value
    try:
        appt.status = AppointmentStatus(new_status)
    except ValueError:
        return jsonify({"error": "Invalid status"}), 400

    history = AppointmentStatusHistory(
        appointment_id=appt.id,
        old_status=old_status,
        new_status=new_status,
        changed_by_user_id=current_user.id,
        reason=reason
    )
    db.session.add(history)
    db.session.commit()

    return jsonify({"success": True, "status": new_status})


@hospital_admin_bp.route("/departments", methods=["GET"])
@require_hospital_admin
def list_departments():
    hospital = get_admin_hospital()
    if not hospital:
        return jsonify({"error": "No hospital found"}), 404

    departments = Department.query.filter_by(hospital_id=hospital.id).all()
    return jsonify({"departments": [d.to_dict() for d in departments]})


@hospital_admin_bp.route("/departments", methods=["POST"])
@require_hospital_admin
def add_department():
    hospital = get_admin_hospital()
    if not hospital:
        return jsonify({"error": "No hospital found"}), 404

    data = request.get_json(silent=True) or {}
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400

    dept = Department(
        hospital_id=hospital.id,
        name=data["name"].strip(),
        slug=slugify(data["name"]),
        description=data.get("description"),
        icon=data.get("icon"),
        floor=data.get("floor"),
        room_number=data.get("room_number"),
    )
    db.session.add(dept)
    db.session.commit()
    return jsonify({"success": True, "department": dept.to_dict()}), 201


@hospital_admin_bp.route("/queue", methods=["GET"])
@require_hospital_admin
def queue_management():
    hospital = get_admin_hospital()
    if not hospital:
        return jsonify({"error": "No hospital found"}), 404

    doctor_id = request.args.get("doctor_id", type=int)
    today = date.today()

    q = QueueToken.query.filter_by(
        hospital_id=hospital.id,
        queue_date=today
    )
    if doctor_id:
        q = q.filter_by(doctor_id=doctor_id)

    q = q.order_by(QueueToken.token_number)
    tokens = q.all()

    result = []
    for t in tokens:
        d = t.to_dict()
        if t.appointment:
            d["patient_name"] = t.appointment.patient_name
            d["doctor_name"] = (f"Dr. {t.appointment.doctor.user.first_name} "
                                f"{t.appointment.doctor.user.last_name}")
        result.append(d)

    return jsonify({"queue": result})


@hospital_admin_bp.route("/queue/<int:token_id>/status", methods=["PUT"])
@require_hospital_admin
def update_queue_status(token_id):
    from datetime import datetime, timezone
    hospital = get_admin_hospital()
    if current_user.role != UserRole.SUPER_ADMIN and not hospital:
        return jsonify({"error": "No hospital assigned"}), 403
    token = QueueToken.query.get(token_id)
    if not token:
        return jsonify({"error": "Token not found"}), 404
    if current_user.role != UserRole.SUPER_ADMIN and token.hospital_id != hospital.id:
        return jsonify({"error": "Unauthorized"}), 403

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    allowed_statuses = {
        "waiting", "called", "in_consultation", "completed", "skipped"
    }
    if not isinstance(new_status, str) or new_status not in allowed_statuses:
        return jsonify({"error": "Invalid queue status"}), 400
    token.status = new_status
    db.session.commit()
    return jsonify({"success": True, "token": token.to_dict()})
