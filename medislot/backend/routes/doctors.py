"""Doctor discovery and profile routes."""
from flask import Blueprint, request, jsonify
from sqlalchemy import or_

from ..models.database import db
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.review import Review
from ..models.schedule import DoctorSchedule

doctors_bp = Blueprint("doctors", __name__, url_prefix="/api/doctors")


@doctors_bp.route("/", methods=["GET"])
def list_doctors():
    """Search and filter doctors."""
    query_text = request.args.get("q", "").strip()
    speciality = request.args.get("speciality", "").strip()
    hospital_id = request.args.get("hospital_id", type=int)
    city = request.args.get("city", "").strip()
    min_experience = request.args.get("min_experience", type=int)
    max_fee = request.args.get("max_fee", type=float)
    min_rating = request.args.get("min_rating", type=float)
    sort_by = request.args.get("sort_by", "rating")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 12))

    q = Doctor.query.filter_by(is_active=True, is_accepting_appointments=True)

    if query_text:
        from ..models.user import User
        user_ids = db.session.query(User.id).filter(
            or_(
                User.first_name.ilike(f"%{query_text}%"),
                User.last_name.ilike(f"%{query_text}%"),
            )
        ).subquery()
        q = q.filter(or_(
            Doctor.user_id.in_(user_ids),
            Doctor.speciality.ilike(f"%{query_text}%"),
        ))

    if speciality:
        q = q.filter(Doctor.speciality_slug == speciality)

    if hospital_id:
        hospital_doctor_ids = db.session.query(
            DoctorHospitalAssignment.doctor_id
        ).filter_by(hospital_id=hospital_id, is_active=True).subquery()
        q = q.filter(Doctor.id.in_(hospital_doctor_ids))

    if city:
        from ..models.hospital import Hospital
        city_hospital_ids = db.session.query(Hospital.id).filter(
            Hospital.city.ilike(f"%{city}%")
        ).subquery()
        city_doctor_ids = db.session.query(
            DoctorHospitalAssignment.doctor_id
        ).filter(
            DoctorHospitalAssignment.hospital_id.in_(city_hospital_ids),
            DoctorHospitalAssignment.is_active == True
        ).subquery()
        q = q.filter(Doctor.id.in_(city_doctor_ids))

    if min_experience is not None:
        q = q.filter(Doctor.experience_years >= min_experience)

    if max_fee is not None:
        q = q.filter(Doctor.consultation_fee <= max_fee)

    if min_rating is not None:
        q = q.filter(Doctor.overall_rating >= min_rating)

    if sort_by == "rating":
        q = q.order_by(Doctor.overall_rating.desc())
    elif sort_by == "experience":
        q = q.order_by(Doctor.experience_years.desc())
    elif sort_by == "fee_low":
        q = q.order_by(Doctor.consultation_fee.asc())
    elif sort_by == "fee_high":
        q = q.order_by(Doctor.consultation_fee.desc())
    else:
        q = q.order_by(Doctor.overall_rating.desc())

    total = q.count()
    doctors = q.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "doctors": [d.to_dict() for d in doctors],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    })


@doctors_bp.route("/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)

    reviews = Review.query.filter_by(
        doctor_id=doctor.id, is_approved=True
    ).order_by(Review.created_at.desc()).limit(10).all()

    schedules = DoctorSchedule.query.filter_by(
        doctor_id=doctor.id, is_active=True
    ).order_by(DoctorSchedule.day_of_week).all()

    data = doctor.to_dict(include_schedule=True)
    data["reviews"] = [r.to_dict() for r in reviews]
    data["schedules"] = [s.to_dict() for s in schedules]

    return jsonify(data)


@doctors_bp.route("/<int:doctor_id>/availability", methods=["GET"])
def get_availability(doctor_id):
    """Return available dates for calendar display."""
    from datetime import date, timedelta
    from ..utils.slot_engine import get_doctor_availability

    doctor = Doctor.query.get_or_404(doctor_id)
    if not doctor.is_active or not doctor.is_accepting_appointments:
        return jsonify({"availability": {}})
    hospital_id = request.args.get("hospital_id", type=int)

    if not hospital_id:
        # Use primary hospital
        assignment = DoctorHospitalAssignment.query.filter_by(
            doctor_id=doctor_id, is_active=True, is_primary=True
        ).first()
        if not assignment:
            assignment = DoctorHospitalAssignment.query.filter_by(
                doctor_id=doctor_id, is_active=True
            ).first()
        if assignment:
            hospital_id = assignment.hospital_id

    if not hospital_id or not DoctorHospitalAssignment.query.filter_by(
            doctor_id=doctor_id, hospital_id=hospital_id, is_active=True
    ).first():
        return jsonify({"error": "Doctor is not assigned to this hospital"}), 404

    start_date = date.today()
    days = request.args.get("days", default=30, type=int)
    if days is None or not 1 <= days <= 90:
        return jsonify({"error": "days must be between 1 and 90"}), 400

    availability = get_doctor_availability(doctor_id, hospital_id, start_date, days)
    return jsonify({"availability": availability})


@doctors_bp.route("/<int:doctor_id>/slots", methods=["GET"])
def get_slots(doctor_id):
    """Return available time slots for a specific date."""
    from datetime import date
    from ..utils.slot_engine import get_available_slots, generate_slots_for_date
    from ..models.appointment import AppointmentSlot

    slot_date_str = request.args.get("date")
    hospital_id = request.args.get("hospital_id", type=int)

    if not slot_date_str or not hospital_id:
        return jsonify({"error": "date and hospital_id are required"}), 400

    try:
        slot_date = date.fromisoformat(slot_date_str)
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    if slot_date < date.today():
        return jsonify({"slots": [], "message": "Cannot book past dates"})

    doctor = Doctor.query.get_or_404(doctor_id)
    if not DoctorHospitalAssignment.query.filter_by(
            doctor_id=doctor_id, hospital_id=hospital_id, is_active=True
    ).first():
        return jsonify({"error": "Doctor is not assigned to this hospital"}), 404
    if not doctor.is_active or not doctor.is_accepting_appointments:
        return jsonify({"slots": [], "message": "Doctor is not accepting appointments"})

    # Generate and get slots
    all_slots = generate_slots_for_date(doctor_id, hospital_id, slot_date)
    if slot_date == date.today():
        from datetime import datetime
        current_time = datetime.now().time()
        all_slots = [
            slot for slot in all_slots
            if datetime.strptime(slot.start_time, "%H:%M").time() > current_time
        ]
    available = get_available_slots(doctor_id, hospital_id, slot_date)

    available_ids = {s.id for s in available}

    result = []
    for slot in all_slots:
        result.append({
            "id": slot.id,
            "start_time": slot.start_time,
            "end_time": slot.end_time,
            "status": slot.status.value,
            "available": slot.id in available_ids,
            "display_time": _format_time(slot.start_time),
        })

    return jsonify({"slots": result, "date": slot_date_str})


def _format_time(t: str) -> str:
    h, m = map(int, t.split(":"))
    p = "AM" if h < 12 else "PM"
    return f"{h % 12 or 12:02d}:{m:02d} {p}"
