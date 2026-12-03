"""Patient profile and dashboard routes."""
from flask import Blueprint, request, jsonify
from flask_login import current_user

from ..models.database import db
from ..models.patient import Patient, FamilyMember, Gender, BloodGroup
from ..models.medical import MedicalRecord
from ..models.notification import Notification
from ..utils.auth import api_login_required

patient_bp = Blueprint("patient", __name__, url_prefix="/api/patient")


@patient_bp.route("/profile", methods=["GET"])
@api_login_required
def get_profile():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    data = patient.to_dict()
    data["user"] = current_user.to_dict()
    data["family_members"] = [fm.to_dict() for fm in patient.family_members.all()]
    return jsonify(data)


@patient_bp.route("/profile", methods=["PUT"])
@api_login_required
def update_profile():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    data = request.get_json(silent=True) or {}

    # Update user fields
    if "first_name" in data:
        current_user.first_name = data["first_name"].strip()
    if "last_name" in data:
        current_user.last_name = data["last_name"].strip()
    if "mobile" in data:
        current_user.mobile = data["mobile"].strip() or None

    # Update patient fields
    if "date_of_birth" in data:
        from datetime import date
        try:
            patient.date_of_birth = date.fromisoformat(data["date_of_birth"])
        except (ValueError, TypeError):
            pass

    if "gender" in data:
        try:
            patient.gender = Gender(data["gender"])
        except ValueError:
            pass

    if "blood_group" in data:
        try:
            patient.blood_group = BloodGroup(data["blood_group"])
        except ValueError:
            pass

    for field in ["address", "city", "state", "pincode",
                  "emergency_contact_name", "emergency_contact_mobile",
                  "allergies", "chronic_conditions"]:
        if field in data:
            setattr(patient, field, data[field])

    db.session.commit()
    return jsonify({"success": True, "message": "Profile updated"})


@patient_bp.route("/family-members", methods=["GET"])
@api_login_required
def list_family():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    return jsonify({"family_members": [fm.to_dict() for fm in patient.family_members.all()]})


@patient_bp.route("/family-members", methods=["POST"])
@api_login_required
def add_family_member():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    data = request.get_json(silent=True) or {}
    if not data.get("name") or not data.get("relationship"):
        return jsonify({"error": "name and relationship are required"}), 400

    fm = FamilyMember(
        patient_id=patient.id,
        name=data["name"].strip(),
        relationship=data["relationship"].strip(),
        mobile=data.get("mobile"),
        allergies=data.get("allergies"),
        chronic_conditions=data.get("chronic_conditions"),
    )

    if data.get("date_of_birth"):
        from datetime import date
        try:
            fm.date_of_birth = date.fromisoformat(data["date_of_birth"])
        except (ValueError, TypeError):
            pass

    if data.get("gender"):
        try:
            fm.gender = Gender(data["gender"])
        except ValueError:
            pass

    db.session.add(fm)
    db.session.commit()
    return jsonify({"success": True, "family_member": fm.to_dict()}), 201


@patient_bp.route("/family-members/<int:fm_id>", methods=["DELETE"])
@api_login_required
def delete_family_member(fm_id):
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    fm = FamilyMember.query.filter_by(id=fm_id, patient_id=patient.id).first()
    if not fm:
        return jsonify({"error": "Not found"}), 404
    db.session.delete(fm)
    db.session.commit()
    return jsonify({"success": True})


@patient_bp.route("/notifications", methods=["GET"])
@api_login_required
def get_notifications():
    page = int(request.args.get("page", 1))
    per_page = 20
    q = Notification.query.filter_by(user_id=current_user.id).order_by(
        Notification.created_at.desc()
    )
    total = q.count()
    notifications = q.offset((page - 1) * per_page).limit(per_page).all()
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()

    return jsonify({
        "notifications": [n.to_dict() for n in notifications],
        "total": total,
        "unread": unread
    })


@patient_bp.route("/notifications/<int:notif_id>/read", methods=["POST"])
@api_login_required
def mark_notification_read(notif_id):
    from datetime import datetime, timezone
    n = Notification.query.filter_by(id=notif_id, user_id=current_user.id).first()
    if n:
        n.is_read = True
        n.read_at = datetime.now(timezone.utc)
        db.session.commit()
    return jsonify({"success": True})


@patient_bp.route("/notifications/mark-all-read", methods=["POST"])
@api_login_required
def mark_all_read():
    from datetime import datetime, timezone
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({
        "is_read": True,
        "read_at": datetime.now(timezone.utc)
    })
    db.session.commit()
    return jsonify({"success": True})
