"""
Appointment booking, management, and cancellation routes.
Core booking flow with double-booking prevention.
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date, timezone
from sqlalchemy.exc import IntegrityError

from ..models.database import db
from ..models.appointment import (
    Appointment, AppointmentSlot, AppointmentStatus,
    AppointmentStatusHistory, SlotReservation, SlotStatus
)
from ..models.payment import Payment, PaymentMethod, PaymentStatus
from ..models.queue import QueueToken
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.hospital import Hospital
from ..models.patient import Patient, FamilyMember
from ..utils.slot_engine import reserve_slot, confirm_slot, finalize_booking
from ..utils.notifications import notify_booking_confirmation, notify_appointment_cancellation
from ..utils.auth import api_login_required

appointments_bp = Blueprint("appointments", __name__, url_prefix="/api/appointments")


@appointments_bp.route("/reserve-slot", methods=["POST"])
@api_login_required
def reserve_slot_endpoint():
    """Step 1: Reserve a slot during checkout (10-minute hold)."""
    data = request.get_json(silent=True) or {}
    slot_id = data.get("slot_id")

    if not slot_id:
        return jsonify({"error": "slot_id is required"}), 400

    slot = AppointmentSlot.query.get(slot_id)
    if not slot:
        return jsonify({"error": "Slot not found"}), 404

    result = reserve_slot(slot_id, current_user.id)
    return jsonify(result), (200 if result["success"] else 409)


@appointments_bp.route("/book", methods=["POST"])
@api_login_required
def book_appointment():
    """
    Book an appointment.
    Validates reservation token, creates appointment, marks slot as booked.
    Double-booking prevented via unique constraint + row locking.
    """
    data = request.get_json(silent=True) or {}

    # Required fields
    required = ["slot_id", "reservation_token", "patient_name",
                "patient_mobile", "doctor_id", "hospital_id"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"{field} is required"}), 400

    slot_id = data["slot_id"]
    reservation_token = data["reservation_token"]
    doctor_id = data["doctor_id"]
    hospital_id = data["hospital_id"]
    department_id = data.get("department_id")
    payment_method = data.get("payment_method", "pay_at_hospital")

    # Validate reservation
    result = confirm_slot(slot_id, reservation_token, current_user.id)
    if not result["valid"]:
        return jsonify({"error": result["error"]}), 409

    # Get slot
    slot = AppointmentSlot.query.with_for_update().get(slot_id)
    if not slot or slot.status == SlotStatus.BOOKED:
        return jsonify({"error": "Slot is no longer available."}), 409

    if slot.doctor_id != doctor_id or slot.hospital_id != hospital_id:
        return jsonify({"error": "Slot does not belong to the selected doctor and hospital"}), 409

    # Get entities
    doctor = Doctor.query.get(doctor_id)
    hospital = Hospital.query.get(hospital_id)
    patient = Patient.query.filter_by(user_id=current_user.id).first()

    if not doctor or not hospital or not patient:
        return jsonify({"error": "Invalid doctor, hospital, or patient"}), 400
    if (not doctor.is_active or not doctor.is_accepting_appointments or
            not hospital.is_active):
        return jsonify({"error": "Doctor or hospital is not accepting appointments"}), 409

    assignment = DoctorHospitalAssignment.query.filter_by(
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        is_active=True
    ).first()
    if not assignment:
        return jsonify({"error": "Doctor is not assigned to the selected hospital"}), 400

    # Determine consultation fee
    from ..models.department import Department
    if department_id:
        department = Department.query.filter_by(
            id=department_id,
            hospital_id=hospital_id,
            is_active=True
        ).first()
        if not department:
            return jsonify({"error": "Invalid department for the selected hospital"}), 400
    fee = (assignment.consultation_fee_override if assignment and
           assignment.consultation_fee_override else doctor.consultation_fee)

    # Determine if patient or family member
    family_member_id = data.get("family_member_id")
    if family_member_id:
        family_member = FamilyMember.query.filter_by(
            id=family_member_id,
            patient_id=patient.id
        ).first()
        if not family_member:
            return jsonify({"error": "Invalid family member"}), 400

    # Create appointment
    appointment = Appointment(
        patient_id=patient.id,
        family_member_id=family_member_id,
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        department_id=department_id,
        slot_id=slot_id,
        patient_name=data["patient_name"],
        patient_age=data.get("patient_age"),
        patient_gender=data.get("patient_gender"),
        patient_mobile=data["patient_mobile"],
        patient_email=data.get("patient_email", current_user.email),
        reason_for_visit=data.get("reason_for_visit"),
        medical_history=data.get("medical_history"),
        consultation_fee=fee,
        payment_required=(fee > 0),
        status=AppointmentStatus.CONFIRMED,
    )
    db.session.add(appointment)
    try:
        db.session.flush()  # get appointment.id
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Slot was just booked. Please select another."}), 409

    # Finalize slot booking (marks as BOOKED, marks reservation converted)
    finalize_result = finalize_booking(slot_id, reservation_token, current_user.id)
    if not finalize_result.get("success"):
        db.session.rollback()
        return jsonify({"error": finalize_result.get("error", "Booking failed")}), 409

    # Status history
    history = AppointmentStatusHistory(
        appointment_id=appointment.id,
        old_status=None,
        new_status=AppointmentStatus.CONFIRMED.value,
        changed_by_user_id=current_user.id,
        reason="Initial booking"
    )
    db.session.add(history)

    # Create payment record
    if payment_method == "online":
        pm = PaymentMethod.ONLINE
        ps = PaymentStatus.PENDING
    else:
        pm = PaymentMethod.PAY_AT_HOSPITAL
        ps = PaymentStatus.PENDING if fee > 0 else PaymentStatus.PAID

    payment = Payment(
        appointment_id=appointment.id,
        amount=fee,
        method=pm,
        status=ps,
    )
    db.session.add(payment)

    # Generate queue token
    Doctor.query.with_for_update().filter_by(id=doctor_id).first()
    from sqlalchemy import func
    latest_token = db.session.query(func.max(QueueToken.token_number)).filter_by(
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        queue_date=slot.slot_date
    ).scalar()

    token = QueueToken(
        appointment_id=appointment.id,
        token_number=(latest_token or 0) + 1,
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        queue_date=slot.slot_date,
        status="waiting"
    )
    db.session.add(token)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Slot was just booked. Please select another."}), 409

    # Send notification
    try:
        notify_booking_confirmation(appointment)
    except Exception:
        pass  # Don't fail booking if notification fails

    return jsonify({
        "success": True,
        "appointment_id": appointment.appointment_id,
        "appointment": appointment.to_dict(),
        "token_number": token.token_number,
        "payment": payment.to_dict(),
        "message": "Appointment booked successfully!"
    }), 201


@appointments_bp.route("/<appointment_id>", methods=["GET"])
@api_login_required
def get_appointment(appointment_id):
    appt = Appointment.query.filter_by(appointment_id=appointment_id).first()
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    from ..models.user import UserRole
    authorized = current_user.role == UserRole.SUPER_ADMIN

    if current_user.role == UserRole.PATIENT:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        authorized = bool(patient and appt.patient_id == patient.id)
    elif current_user.role == UserRole.DOCTOR:
        authorized = bool(appt.doctor and appt.doctor.user_id == current_user.id)
    elif current_user.role == UserRole.HOSPITAL_ADMIN:
        admin_hospital = Hospital.query.filter_by(
            admin_user_id=current_user.id, is_active=True
        ).first()
        authorized = bool(admin_hospital and appt.hospital_id == admin_hospital.id)

    if not authorized:
        return jsonify({"error": "Unauthorized"}), 403

    data = appt.to_dict()
    if appt.queue_token:
        data["queue_token"] = appt.queue_token.to_dict()
    if appt.payment:
        data["payment"] = appt.payment.to_dict()

    return jsonify(data)


@appointments_bp.route("/<appointment_id>/cancel", methods=["POST"])
@api_login_required
def cancel_appointment(appointment_id):
    appt = Appointment.query.with_for_update().filter_by(
        appointment_id=appointment_id
    ).first()
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    # Authorization
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    from ..models.user import UserRole
    is_super_admin = current_user.role == UserRole.SUPER_ADMIN
    is_hospital_admin = False
    if current_user.role == UserRole.HOSPITAL_ADMIN:
        admin_hospital = Hospital.query.filter_by(
            admin_user_id=current_user.id, is_active=True
        ).first()
        is_hospital_admin = bool(
            admin_hospital and appt.hospital_id == admin_hospital.id
        )
    is_doctor = (current_user.role == UserRole.DOCTOR and
                 appt.doctor and appt.doctor.user_id == current_user.id)

    if not (is_super_admin or is_hospital_admin or is_doctor or
            (patient and appt.patient_id == patient.id)):
        return jsonify({"error": "Unauthorized"}), 403

    if appt.status in (AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED):
        return jsonify({"error": f"Cannot cancel a {appt.status.value} appointment"}), 400

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "Cancelled by patient")

    # Update appointment
    old_status = appt.status.value
    appt.status = AppointmentStatus.CANCELLED
    appt.cancellation_reason = reason
    appt.cancelled_by = current_user.role.value
    appt.cancelled_at = datetime.now(timezone.utc)

    # Release the slot
    slot = AppointmentSlot.query.with_for_update().get(appt.slot_id)
    if slot:
        slot.status = SlotStatus.AVAILABLE
        reservation = SlotReservation.query.filter_by(slot_id=slot.id).first()
        if reservation and reservation.is_converted:
            db.session.delete(reservation)

    if appt.queue_token:
        appt.queue_token.status = "cancelled"
    if appt.payment and appt.payment.status == PaymentStatus.PENDING:
        appt.payment.status = PaymentStatus.FAILED
        appt.payment.notes = f"Appointment cancelled: {reason}"

    # Status history
    history = AppointmentStatusHistory(
        appointment_id=appt.id,
        old_status=old_status,
        new_status=AppointmentStatus.CANCELLED.value,
        changed_by_user_id=current_user.id,
        reason=reason
    )
    db.session.add(history)
    db.session.commit()

    try:
        notify_appointment_cancellation(appt, current_user.role.value)
    except Exception:
        pass

    return jsonify({"success": True, "message": "Appointment cancelled"})


@appointments_bp.route("/<appointment_id>/reschedule", methods=["POST"])
@api_login_required
def reschedule_appointment(appointment_id):
    appt = Appointment.query.with_for_update().filter_by(
        appointment_id=appointment_id
    ).first()
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient or appt.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403

    if appt.status in (AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED):
        return jsonify({"error": f"Cannot reschedule a {appt.status.value} appointment"}), 400

    data = request.get_json(silent=True) or {}
    new_slot_id = data.get("new_slot_id")
    new_reservation_token = data.get("reservation_token")

    if not new_slot_id or not new_reservation_token:
        return jsonify({"error": "new_slot_id and reservation_token required"}), 400

    # Validate new reservation
    result = confirm_slot(new_slot_id, new_reservation_token, current_user.id)
    if not result["valid"]:
        return jsonify({"error": result["error"]}), 409

    new_slot = AppointmentSlot.query.with_for_update().get(new_slot_id)
    if not new_slot or new_slot.status == SlotStatus.BOOKED:
        return jsonify({"error": "New slot not available"}), 409
    if (new_slot.doctor_id != appt.doctor_id or
            new_slot.hospital_id != appt.hospital_id):
        return jsonify({"error": "New slot does not belong to this appointment"}), 409

    # Release old slot
    old_slot = AppointmentSlot.query.with_for_update().get(appt.slot_id)
    if old_slot:
        old_slot.status = SlotStatus.AVAILABLE
        old_reservation = SlotReservation.query.filter_by(
            slot_id=old_slot.id
        ).first()
        if old_reservation and old_reservation.is_converted:
            db.session.delete(old_reservation)

    # Finalize new slot
    finalize_result = finalize_booking(
        new_slot_id, new_reservation_token, current_user.id
    )
    if not finalize_result.get("success"):
        db.session.rollback()
        return jsonify({"error": "Failed to book new slot"}), 409

    old_status = appt.status.value
    appt.slot_id = new_slot_id
    appt.status = AppointmentStatus.RESCHEDULED
    if appt.queue_token:
        if appt.queue_token.queue_date != new_slot.slot_date:
            from sqlalchemy import func
            Doctor.query.with_for_update().filter_by(id=appt.doctor_id).first()
            latest_token = db.session.query(func.max(QueueToken.token_number)).filter_by(
                doctor_id=appt.doctor_id,
                hospital_id=appt.hospital_id,
                queue_date=new_slot.slot_date
            ).scalar()
            appt.queue_token.token_number = (latest_token or 0) + 1
            appt.queue_token.queue_date = new_slot.slot_date
        appt.queue_token.status = "waiting"
        appt.queue_token.checked_in_at = None
        appt.queue_token.called_at = None
        appt.queue_token.completed_at = None

    history = AppointmentStatusHistory(
        appointment_id=appt.id,
        old_status=old_status,
        new_status=AppointmentStatus.RESCHEDULED.value,
        changed_by_user_id=current_user.id,
        reason="Rescheduled by patient"
    )
    db.session.add(history)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Could not safely reschedule this appointment."}), 409

    return jsonify({
        "success": True,
        "message": "Appointment rescheduled",
        "appointment": appt.to_dict()
    })


@appointments_bp.route("/my", methods=["GET"])
@api_login_required
def my_appointments():
    """Get current patient's appointments."""
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    status_filter = request.args.get("status")
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 10))

    q = Appointment.query.filter_by(patient_id=patient.id)
    if status_filter:
        try:
            q = q.filter_by(status=AppointmentStatus(status_filter))
        except ValueError:
            pass

    # Join with slot to order by date
    from ..models.appointment import AppointmentSlot as Slot
    q = q.join(Slot, Appointment.slot_id == Slot.id).order_by(
        Slot.slot_date.desc(), Slot.start_time.desc()
    )

    total = q.count()
    appointments = q.offset((page - 1) * per_page).limit(per_page).all()

    result = []
    for a in appointments:
        d = a.to_dict()
        if a.queue_token:
            d["queue_token"] = a.queue_token.to_dict()
        if a.payment:
            d["payment"] = a.payment.to_dict()
        result.append(d)

    return jsonify({
        "appointments": result,
        "total": total,
        "page": page,
        "pages": (total + per_page - 1) // per_page
    })
