"""Department / speciality routes."""
from flask import Blueprint, jsonify, request

from ..models.database import db
from ..models.department import Department, SPECIALITIES
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.hospital import Hospital

departments_bp = Blueprint("departments", __name__, url_prefix="/api/departments")


@departments_bp.route("/specialities", methods=["GET"])
def list_specialities():
    """Return all platform-wide medical specialities."""
    return jsonify({"specialities": SPECIALITIES})


@departments_bp.route("/specialities/<slug>", methods=["GET"])
def get_speciality(slug):
    """Get speciality with matching hospitals and doctors."""
    spec = next((s for s in SPECIALITIES if s["slug"] == slug), None)
    if not spec:
        return jsonify({"error": "Speciality not found"}), 404

    # Hospitals with this department
    depts = Department.query.filter_by(slug=slug, is_active=True).all()
    hospital_ids = list({d.hospital_id for d in depts})
    hospitals = Hospital.query.filter(
        Hospital.id.in_(hospital_ids), Hospital.is_active == True
    ).limit(10).all()

    # Doctors with this speciality
    doctors = Doctor.query.filter_by(
        speciality_slug=slug, is_active=True, is_accepting_appointments=True
    ).order_by(Doctor.overall_rating.desc()).limit(12).all()

    return jsonify({
        "speciality": spec,
        "hospitals": [h.to_dict() for h in hospitals],
        "doctors": [d.to_dict() for d in doctors],
    })
