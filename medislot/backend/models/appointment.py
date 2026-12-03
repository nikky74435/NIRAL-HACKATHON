from .database import db
from datetime import datetime, timezone
import enum
import uuid
from sqlalchemy import Index, text


class AppointmentStatus(enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"
    NO_SHOW = "no_show"


class ConsultationType(enum.Enum):
    IN_PERSON = "in_person"
    ONLINE = "online"


class SlotStatus(enum.Enum):
    AVAILABLE = "available"
    RESERVED = "reserved"   # temporarily held during checkout
    BOOKED = "booked"
    BLOCKED = "blocked"


class AppointmentSlot(db.Model):
    """
    Represents a single bookable time slot for a doctor.
    Generated dynamically or pre-generated for a specific date.
    """
    __tablename__ = "appointment_slots"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    slot_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(10), nullable=False)  # "09:00"
    end_time = db.Column(db.String(10), nullable=False)    # "09:15"
    status = db.Column(db.Enum(SlotStatus), default=SlotStatus.AVAILABLE)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint("doctor_id", "hospital_id", "slot_date", "start_time",
                            name="uq_doctor_slot"),
    )

    doctor = db.relationship("Doctor")
    hospital = db.relationship("Hospital")
    reservation = db.relationship("SlotReservation", back_populates="slot",
                                  uselist=False, cascade="all, delete-orphan")
    appointment = db.relationship("Appointment", back_populates="slot", uselist=False)

    def to_dict(self):
        return {
            "id": self.id,
            "doctor_id": self.doctor_id,
            "hospital_id": self.hospital_id,
            "slot_date": self.slot_date.isoformat(),
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": self.status.value,
        }


class SlotReservation(db.Model):
    """
    Temporarily holds a slot for a patient during checkout.
    Released automatically if booking is not completed within the timeout.
    """
    __tablename__ = "slot_reservations"

    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("appointment_slots.id"),
                        unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    reservation_token = db.Column(db.String(100), unique=True,
                                  default=lambda: str(uuid.uuid4()))
    reserved_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_converted = db.Column(db.Boolean, default=False)  # True when booking confirmed

    slot = db.relationship("AppointmentSlot", back_populates="reservation")
    user = db.relationship("User")


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.String(20), unique=True, nullable=False,
                               default=lambda: "MS" + str(uuid.uuid4().hex[:8].upper()))
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    family_member_id = db.Column(db.Integer, db.ForeignKey("family_members.id"), nullable=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("appointment_slots.id"), nullable=False)

    __table_args__ = (
        Index(
            "uq_active_appointment_slot",
            "slot_id",
            unique=True,
            sqlite_where=text("status != 'CANCELLED'"),
            postgresql_where=text("status != 'CANCELLED'"),
        ),
    )

    consultation_type = db.Column(db.Enum(ConsultationType), default=ConsultationType.IN_PERSON)
    status = db.Column(db.Enum(AppointmentStatus), default=AppointmentStatus.CONFIRMED)

    # Patient details at time of booking
    patient_name = db.Column(db.String(200), nullable=False)
    patient_age = db.Column(db.Integer, nullable=True)
    patient_gender = db.Column(db.String(20), nullable=True)
    patient_mobile = db.Column(db.String(20), nullable=False)
    patient_email = db.Column(db.String(255), nullable=True)
    reason_for_visit = db.Column(db.Text, nullable=True)
    medical_history = db.Column(db.Text, nullable=True)

    # Fee
    consultation_fee = db.Column(db.Float, default=0.0)
    payment_required = db.Column(db.Boolean, default=True)

    # Notes
    doctor_notes = db.Column(db.Text, nullable=True)
    follow_up_date = db.Column(db.Date, nullable=True)

    # Cancellation
    cancellation_reason = db.Column(db.Text, nullable=True)
    cancelled_by = db.Column(db.String(50), nullable=True)  # patient, doctor, admin
    cancelled_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    patient = db.relationship("Patient", back_populates="appointments", foreign_keys=[patient_id])
    family_member = db.relationship("FamilyMember", back_populates="appointments",
                                    foreign_keys=[family_member_id])
    doctor = db.relationship("Doctor", back_populates="appointments")
    hospital = db.relationship("Hospital", back_populates="appointments")
    department = db.relationship("Department", back_populates="appointments")
    slot = db.relationship("AppointmentSlot", back_populates="appointment")
    status_history = db.relationship("AppointmentStatusHistory", back_populates="appointment",
                                     cascade="all, delete-orphan", lazy="dynamic")
    payment = db.relationship("Payment", back_populates="appointment", uselist=False)
    queue_token = db.relationship("QueueToken", back_populates="appointment", uselist=False)
    prescriptions = db.relationship("Prescription", back_populates="appointment", lazy="dynamic")
    review = db.relationship("Review", back_populates="appointment", uselist=False)

    def to_dict(self):
        slot = self.slot
        return {
            "id": self.id,
            "appointment_id": self.appointment_id,
            "patient_name": self.patient_name,
            "patient_mobile": self.patient_mobile,
            "patient_email": self.patient_email,
            "patient_age": self.patient_age,
            "patient_gender": self.patient_gender,
            "reason_for_visit": self.reason_for_visit,
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.user.first_name + " " + self.doctor.user.last_name
            if self.doctor and self.doctor.user else None,
            "hospital_id": self.hospital_id,
            "hospital_name": self.hospital.name if self.hospital else None,
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else None,
            "slot_date": slot.slot_date.isoformat() if slot else None,
            "start_time": slot.start_time if slot else None,
            "end_time": slot.end_time if slot else None,
            "consultation_type": self.consultation_type.value,
            "status": self.status.value,
            "consultation_fee": self.consultation_fee,
            "payment_required": self.payment_required,
            "doctor_notes": self.doctor_notes,
            "follow_up_date": self.follow_up_date.isoformat() if self.follow_up_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AppointmentStatusHistory(db.Model):
    __tablename__ = "appointment_status_history"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=False)
    old_status = db.Column(db.String(50), nullable=True)
    new_status = db.Column(db.String(50), nullable=False)
    changed_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    appointment = db.relationship("Appointment", back_populates="status_history")
    changed_by = db.relationship("User")
