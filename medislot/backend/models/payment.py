from .database import db
from datetime import datetime, timezone
import enum


class PaymentStatus(enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class PaymentMethod(enum.Enum):
    ONLINE = "online"
    PAY_AT_HOSPITAL = "pay_at_hospital"
    CASH = "cash"
    UPI = "upi"
    CARD = "card"
    NETBANKING = "netbanking"


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"),
                               unique=True, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default="INR")
    status = db.Column(db.Enum(PaymentStatus), default=PaymentStatus.PENDING)
    method = db.Column(db.Enum(PaymentMethod), default=PaymentMethod.ONLINE)

    # Razorpay fields
    razorpay_order_id = db.Column(db.String(200), nullable=True)
    razorpay_payment_id = db.Column(db.String(200), nullable=True)
    razorpay_signature = db.Column(db.String(500), nullable=True)

    transaction_id = db.Column(db.String(200), nullable=True)
    paid_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    appointment = db.relationship("Appointment", back_populates="payment")
    refunds = db.relationship("Refund", back_populates="payment", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "appointment_id": self.appointment_id,
            "amount": self.amount,
            "currency": self.currency,
            "status": self.status.value,
            "method": self.method.value,
            "transaction_id": self.transaction_id,
            "razorpay_order_id": self.razorpay_order_id,
            "razorpay_payment_id": self.razorpay_payment_id,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Refund(db.Model):
    __tablename__ = "refunds"

    id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    reason = db.Column(db.Text, nullable=True)
    razorpay_refund_id = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(50), default="pending")
    processed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    payment = db.relationship("Payment", back_populates="refunds")
