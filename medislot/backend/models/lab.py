from .database import db
from datetime import datetime, timezone


class LabTest(db.Model):
    __tablename__ = "lab_tests"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    name = db.Column(db.String(300), nullable=False)
    code = db.Column(db.String(50), nullable=True)
    category = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    preparation_instructions = db.Column(db.Text, nullable=True)
    turnaround_hours = db.Column(db.Integer, nullable=True)
    is_home_collection = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    hospital = db.relationship("Hospital")
    bookings = db.relationship("LabBooking", back_populates="lab_test", lazy="dynamic")


class LabBooking(db.Model):
    __tablename__ = "lab_bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    lab_test_id = db.Column(db.Integer, db.ForeignKey("lab_tests.id"), nullable=False)
    collection_date = db.Column(db.Date, nullable=False)
    collection_time = db.Column(db.String(10), nullable=True)
    is_home_collection = db.Column(db.Boolean, default=False)
    collection_address = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default="booked")
    amount = db.Column(db.Float, nullable=False)
    report_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    patient = db.relationship("Patient")
    lab_test = db.relationship("LabTest", back_populates="bookings")
