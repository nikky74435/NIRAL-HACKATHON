"""Doctor portal routes."""
from flask import Blueprint, request, jsonify
from flask_login import current_user
from datetime import date, datetime, timezone

from ..models.database import db
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.appointment import Appointment, AppointmentStatus, AppointmentStatusHistory
from ..models.schedule import DoctorSchedule, DoctorBreak, DoctorLeave
from ..models.queue import QueueToken
from ..utils.auth import doctor_required, api_login_required
from ..models.user import UserRole

doctor_portal_bp = Blueprint("doctor_portal", __name__, url_prefix="/api/doctor")


def get_current_doctor():
    return Doctor.query.filter_by(user_id=current_user.id).first()


@doctor_portal_bp.route("/profile", methods=["GET"])
@api_login_required
def get_profile():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404
    return jsonify(doctor.to_dict())


@doctor_portal_bp.route("/appointments/today", methods=["GET"])
@api_login_required
def today_appointments():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    if not doctor:
        return jsonify({"error": "Not found"}), 404

    from ..models.appointment import AppointmentSlot
    today = date.today()
    appointments = Appointment.query.join(
        AppointmentSlot, Appointment.slot_id == AppointmentSlot.id
    ).filter(
        Appointment.doctor_id == doctor.id,
        AppointmentSlot.slot_date == today,
        Appointment.status.notin_([AppointmentStatus.CANCELLED])
    ).order_by(AppointmentSlot.start_time).all()

    result = []
    for a in appointments:
        d = a.to_dict()
        if a.queue_token:
            d["queue_token"] = a.queue_token.to_dict()
        result.append(d)

    return jsonify({"appointments": result, "count": len(result)})


@doctor_portal_bp.route("/appointments/upcoming", methods=["GET"])
@api_login_required
def upcoming_appointments():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    if not doctor:
        return jsonify({"error": "Not found"}), 404

    from ..models.appointment import AppointmentSlot
    today = date.today()
    page = int(request.args.get("page", 1))
    per_page = 10

    q = Appointment.query.join(
        AppointmentSlot, Appointment.slot_id == AppointmentSlot.id
    ).filter(
        Appointment.doctor_id == doctor.id,
        AppointmentSlot.slot_date >= today,
        Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.RESCHEDULED])
    ).order_by(AppointmentSlot.slot_date, AppointmentSlot.start_time)

    total = q.count()
    appointments = q.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "appointments": [a.to_dict() for a in appointments],
        "total": total,
        "page": page,
    })


@doctor_portal_bp.route("/appointments/<appointment_id>/status", methods=["PUT"])
@api_login_required
def update_appointment_status(appointment_id):
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    appt = Appointment.query.filter_by(appointment_id=appointment_id).first()
    if not appt or appt.doctor_id != doctor.id:
        return jsonify({"error": "Not found"}), 404

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    notes = data.get("notes")

    valid_transitions = {
        "confirmed": ["checked_in", "in_progress", "cancelled"],
        "checked_in": ["in_progress", "cancelled"],
        "in_progress": ["completed", "cancelled"],
    }

    current = appt.status.value
    if new_status not in valid_transitions.get(current, []):
        return jsonify({"error": f"Cannot transition from {current} to {new_status}"}), 400

    old_status = appt.status.value
    appt.status = AppointmentStatus(new_status)
    if notes:
        appt.doctor_notes = notes

    history = AppointmentStatusHistory(
        appointment_id=appt.id,
        old_status=old_status,
        new_status=new_status,
        changed_by_user_id=current_user.id
    )
    db.session.add(history)

    # Update queue token
    if appt.queue_token:
        if new_status == "in_progress":
            appt.queue_token.status = "in_consultation"
            appt.queue_token.called_at = datetime.now(timezone.utc)
        elif new_status == "completed":
            appt.queue_token.status = "completed"
            appt.queue_token.completed_at = datetime.now(timezone.utc)

    db.session.commit()
    return jsonify({"success": True, "status": new_status})


@doctor_portal_bp.route("/schedule", methods=["GET"])
@api_login_required
def get_schedule():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    if not doctor:
        return jsonify({"error": "Not found"}), 404

    schedules = DoctorSchedule.query.filter_by(
        doctor_id=doctor.id, is_active=True
    ).order_by(DoctorSchedule.day_of_week).all()

    breaks = DoctorBreak.query.filter_by(
        doctor_id=doctor.id, is_active=True
    ).all()

    leaves = DoctorLeave.query.filter(
        DoctorLeave.doctor_id == doctor.id,
        DoctorLeave.end_date >= date.today()
    ).all()

    return jsonify({
        "schedules": [s.to_dict() for s in schedules],
        "breaks": [b.to_dict() for b in breaks],
        "leaves": [l.to_dict() for l in leaves],
    })


@doctor_portal_bp.route("/schedule", methods=["POST"])
@api_login_required
def add_schedule():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    data = request.get_json(silent=True) or {}

    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404
    try:
        hospital_id = int(data["hospital_id"])
        day_of_week = int(data["day_of_week"])
        duration = int(data.get("slot_duration_minutes", 15))
        start = datetime.strptime(data["start_time"], "%H:%M").time()
        end = datetime.strptime(data["end_time"], "%H:%M").time()
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Valid hospital, day, start_time, and end_time are required"}), 400

    if (not 0 <= day_of_week <= 6 or duration <= 0 or start >= end or
            duration > (end.hour * 60 + end.minute) -
            (start.hour * 60 + start.minute)):
        return jsonify({"error": "Schedule day, duration, or time range is invalid"}), 400
    if not DoctorHospitalAssignment.query.filter_by(
            doctor_id=doctor.id, hospital_id=hospital_id, is_active=True
    ).first():
        return jsonify({"error": "Doctor is not assigned to this hospital"}), 400

    schedules = DoctorSchedule.query.filter_by(
        doctor_id=doctor.id,
        hospital_id=hospital_id,
        day_of_week=day_of_week,
        is_active=True
    ).all()
    if any(start < datetime.strptime(s.end_time, "%H:%M").time() and
           datetime.strptime(s.start_time, "%H:%M").time() < end
           for s in schedules):
        return jsonify({"error": "Schedule overlaps an existing schedule"}), 409

    schedule = DoctorSchedule(
        doctor_id=doctor.id,
        hospital_id=hospital_id,
        day_of_week=day_of_week,
        start_time=start.strftime("%H:%M"),
        end_time=end.strftime("%H:%M"),
        slot_duration_minutes=duration,
    )
    db.session.add(schedule)
    db.session.commit()
    return jsonify({"success": True, "schedule": schedule.to_dict()}), 201


@doctor_portal_bp.route("/leave", methods=["POST"])
@api_login_required
def add_leave():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    data = request.get_json(silent=True) or {}
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404

    try:
        start_date = date.fromisoformat(data["start_date"])
        end_date = date.fromisoformat(data["end_date"])
        hospital_id = data.get("hospital_id")
        if hospital_id is not None:
            hospital_id = int(hospital_id)
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Valid start_date and end_date are required"}), 400
    if start_date > end_date:
        return jsonify({"error": "start_date must be on or before end_date"}), 400
    if hospital_id is not None and not DoctorHospitalAssignment.query.filter_by(
            doctor_id=doctor.id, hospital_id=hospital_id, is_active=True
    ).first():
        return jsonify({"error": "Doctor is not assigned to this hospital"}), 400

    leave = DoctorLeave(
        doctor_id=doctor.id,
        hospital_id=hospital_id,
        start_date=start_date,
        end_date=end_date,
        reason=data.get("reason"),
    )
    db.session.add(leave)
    db.session.commit()
    return jsonify({"success": True, "leave": leave.to_dict()}), 201


@doctor_portal_bp.route("/stats", methods=["GET"])
@api_login_required
def get_stats():
    if current_user.role != UserRole.DOCTOR:
        return jsonify({"error": "Unauthorized"}), 403
    doctor = get_current_doctor()
    if not doctor:
        return jsonify({"error": "Not found"}), 404

    today = date.today()
    from ..models.appointment import AppointmentSlot
    from sqlalchemy import func

    total = Appointment.query.filter_by(doctor_id=doctor.id).count()
    today_count = Appointment.query.join(
        AppointmentSlot
    ).filter(
        Appointment.doctor_id == doctor.id,
        AppointmentSlot.slot_date == today
    ).count()
    completed = Appointment.query.filter_by(
        doctor_id=doctor.id, status=AppointmentStatus.COMPLETED
    ).count()
    cancelled = Appointment.query.filter_by(
        doctor_id=doctor.id, status=AppointmentStatus.CANCELLED
    ).count()

    return jsonify({
        "total_appointments": total,
        "today_appointments": today_count,
        "completed": completed,
        "cancelled": cancelled,
        "rating": doctor.overall_rating,
        "total_reviews": doctor.total_reviews,
    })
