"""Review and rating routes."""
from flask import Blueprint, request, jsonify
from flask_login import current_user

from ..models.database import db
from ..models.review import Review
from ..models.appointment import Appointment, AppointmentStatus
from ..models.patient import Patient
from ..models.doctor import Doctor
from ..models.hospital import Hospital
from ..utils.auth import api_login_required

reviews_bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")


@reviews_bp.route("/", methods=["POST"])
@api_login_required
def submit_review():
    data = request.get_json(silent=True) or {}

    appointment_id_str = data.get("appointment_id")
    if not appointment_id_str:
        return jsonify({"error": "appointment_id required"}), 400

    appt = Appointment.query.filter_by(appointment_id=appointment_id_str).first()
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    if appt.status != AppointmentStatus.COMPLETED:
        return jsonify({"error": "Can only review completed appointments"}), 400

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient or appt.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403

    # Prevent duplicate review
    existing = Review.query.filter_by(appointment_id=appt.id).first()
    if existing:
        return jsonify({"error": "Already reviewed this appointment"}), 409

    doctor_rating = data.get("doctor_rating")
    hospital_rating = data.get("hospital_rating")

    if doctor_rating and not (1 <= int(doctor_rating) <= 5):
        return jsonify({"error": "Rating must be between 1 and 5"}), 400

    review = Review(
        patient_id=patient.id,
        appointment_id=appt.id,
        doctor_id=appt.doctor_id,
        hospital_id=appt.hospital_id,
        doctor_rating=int(doctor_rating) if doctor_rating else None,
        hospital_rating=int(hospital_rating) if hospital_rating else None,
        comment=data.get("comment", "").strip(),
        is_anonymous=data.get("is_anonymous", False),
    )
    db.session.add(review)

    # Update doctor average rating
    if doctor_rating and appt.doctor:
        _update_rating(appt.doctor, int(doctor_rating))

    # Update hospital average rating
    if hospital_rating and appt.hospital:
        hospital = Hospital.query.get(appt.hospital_id)
        old_total = hospital.total_reviews
        hospital.overall_rating = (
            (hospital.overall_rating * old_total + int(hospital_rating)) / (old_total + 1)
        )
        hospital.total_reviews += 1

    db.session.commit()
    return jsonify({"success": True, "review": review.to_dict()}), 201


def _update_rating(doctor, new_rating: int):
    old_total = doctor.total_reviews
    doctor.overall_rating = (
        (doctor.overall_rating * old_total + new_rating) / (old_total + 1)
    )
    doctor.total_reviews += 1
