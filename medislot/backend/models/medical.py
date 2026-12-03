from .database import db
from datetime import datetime, timezone


class Prescription(db.Model):
    __tablename__ = "prescriptions"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    medications = db.Column(db.Text, nullable=True)  # JSON
    diagnosis = db.Column(db.Text, nullable=True)
    follow_up_instructions = db.Column(db.Text, nullable=True)
    file_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    appointment = db.relationship("Appointment", back_populates="prescriptions")
    doctor = db.relationship("Doctor", back_populates="prescriptions")
    patient = db.relationship("Patient")


class MedicalRecord(db.Model):
    __tablename__ = "medical_records"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    family_member_id = db.Column(db.Integer, db.ForeignKey("family_members.id"), nullable=True)
    record_type = db.Column(db.String(100), nullable=False)  # prescription, lab_report, scan, etc.
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=True)
    file_url = db.Column(db.String(500), nullable=True)
    file_name = db.Column(db.String(300), nullable=True)
    record_date = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    patient = db.relationship("Patient", back_populates="medical_records")
