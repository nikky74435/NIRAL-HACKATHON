"""Payment routes with Razorpay test mode integration."""
import os
import hmac
import hashlib
from flask import Blueprint, request, jsonify
from flask_login import current_user
from datetime import datetime, timezone

from ..models.database import db
from ..models.payment import Payment, PaymentStatus
from ..models.appointment import Appointment, AppointmentStatus
from ..models.patient import Patient
from ..utils.auth import api_login_required

payments_bp = Blueprint("payments", __name__, url_prefix="/api/payments")

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
RAZORPAY_AVAILABLE = bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)


@payments_bp.route("/create-order/<appointment_id>", methods=["POST"])
@api_login_required
def create_order(appointment_id):
    """Create a Razorpay order for payment."""
    appt = Appointment.query.filter_by(appointment_id=appointment_id).first()
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient or appt.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403
    if appt.status == AppointmentStatus.CANCELLED:
        return jsonify({"error": "Cannot create an order for a cancelled appointment"}), 409

    payment = Payment.query.filter_by(appointment_id=appt.id).first()
    if not payment:
        return jsonify({"error": "Payment record not found"}), 404

    if payment.status == PaymentStatus.PAID:
        return jsonify({"error": "Already paid"}), 400

    amount_paise = int(payment.amount * 100)  # Razorpay uses smallest currency unit

    if RAZORPAY_AVAILABLE:
        try:
            import razorpay
            client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
            order = client.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "payment_capture": 1,
                "notes": {
                    "appointment_id": appointment_id,
                    "patient_name": appt.patient_name,
                }
            })
            payment.razorpay_order_id = order["id"]
            db.session.commit()

            return jsonify({
                "success": True,
                "order_id": order["id"],
                "amount": amount_paise,
                "currency": "INR",
                "key": RAZORPAY_KEY_ID,
                "mode": "live"
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    else:
        # DEV MODE: simulate payment
        import uuid
        fake_order_id = f"order_DEV_{uuid.uuid4().hex[:12]}"
        payment.razorpay_order_id = fake_order_id
        db.session.commit()

        return jsonify({
            "success": True,
            "order_id": fake_order_id,
            "amount": amount_paise,
            "currency": "INR",
            "key": "rzp_test_DEMO",
            "mode": "dev",
            "message": "Development mode: Use simulate-payment endpoint to mark as paid."
        })


@payments_bp.route("/verify", methods=["POST"])
@api_login_required
def verify_payment():
    """Verify Razorpay payment signature."""
    data = request.get_json(silent=True) or {}
    razorpay_order_id = data.get("razorpay_order_id")
    razorpay_payment_id = data.get("razorpay_payment_id")
    razorpay_signature = data.get("razorpay_signature")

    payment = Payment.query.filter_by(razorpay_order_id=razorpay_order_id).first()
    if not payment:
        return jsonify({"error": "Payment not found"}), 404

    appt = payment.appointment
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not appt or not patient or appt.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403

    if not razorpay_order_id or not razorpay_payment_id or not razorpay_signature:
        return jsonify({"error": "Payment verification fields are required"}), 400

    if not RAZORPAY_AVAILABLE:
        return jsonify({"error": "Razorpay is not configured"}), 400

    if RAZORPAY_AVAILABLE:
        # Verify signature
        body = razorpay_order_id + "|" + razorpay_payment_id
        expected = hmac.new(
            RAZORPAY_KEY_SECRET.encode(), body.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected, razorpay_signature):
            return jsonify({"error": "Invalid payment signature"}), 400

    # Mark payment as successful
    payment.status = PaymentStatus.PAID
    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.transaction_id = razorpay_payment_id
    payment.paid_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify({"success": True, "message": "Payment verified"})


@payments_bp.route("/simulate/<appointment_id>", methods=["POST"])
@api_login_required
def simulate_payment(appointment_id):
    """Dev-mode endpoint to simulate payment success."""
    if os.environ.get("MEDISLOT_ENV", "development").lower() == "production":
        return jsonify({"error": "Payment simulation is disabled in production"}), 404
    import uuid
    appt = Appointment.query.filter_by(appointment_id=appointment_id).first()
    if not appt:
        return jsonify({"error": "Not found"}), 404

    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient or appt.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403
    if appt.status == AppointmentStatus.CANCELLED:
        return jsonify({"error": "Cannot simulate payment for a cancelled appointment"}), 409

    payment = Payment.query.filter_by(appointment_id=appt.id).first()
    if not payment:
        return jsonify({"error": "Payment record not found"}), 404
    if payment.status != PaymentStatus.PAID:
        payment.status = PaymentStatus.PAID
        payment.transaction_id = f"TXN_DEV_{uuid.uuid4().hex[:10].upper()}"
        payment.paid_at = datetime.now(timezone.utc)
        db.session.commit()

    return jsonify({
        "success": True,
        "message": "Payment simulated (dev mode)",
        "payment": payment.to_dict() if payment else None
    })


@payments_bp.route("/history", methods=["GET"])
@api_login_required
def payment_history():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        return jsonify({"error": "Not found"}), 404

    appointments = Appointment.query.filter_by(patient_id=patient.id).all()
    appt_ids = [a.id for a in appointments]

    payments = Payment.query.filter(Payment.appointment_id.in_(appt_ids)).order_by(
        Payment.created_at.desc()
    ).all()

    return jsonify({"payments": [p.to_dict() for p in payments]})
