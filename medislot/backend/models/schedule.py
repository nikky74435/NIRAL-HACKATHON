from .database import db
from datetime import datetime, timezone


DAYS_OF_WEEK = {
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
    5: "Saturday",
    6: "Sunday",
}


class DoctorSchedule(db.Model):
    """Weekly recurring schedule for a doctor at a specific hospital."""
    __tablename__ = "doctor_schedules"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)  # 0=Monday ... 6=Sunday
    start_time = db.Column(db.String(10), nullable=False)  # "09:00"
    end_time = db.Column(db.String(10), nullable=False)    # "17:00"
    slot_duration_minutes = db.Column(db.Integer, default=15)
    max_appointments_per_slot = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    doctor = db.relationship("Doctor", back_populates="schedules")
    hospital = db.relationship("Hospital")

    def to_dict(self):
        return {
            "id": self.id,
            "doctor_id": self.doctor_id,
            "hospital_id": self.hospital_id,
            "day_of_week": self.day_of_week,
            "day_name": DAYS_OF_WEEK[self.day_of_week],
            "start_time": self.start_time,
            "end_time": self.end_time,
            "slot_duration_minutes": self.slot_duration_minutes,
            "max_appointments_per_slot": self.max_appointments_per_slot,
            "is_active": self.is_active,
        }


class DoctorBreak(db.Model):
    """Recurring daily break in doctor's schedule (e.g. lunch break)."""
    __tablename__ = "doctor_breaks"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=True)  # None = every day
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    reason = db.Column(db.String(200), nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    doctor = db.relationship("Doctor", back_populates="breaks")

    def to_dict(self):
        return {
            "id": self.id,
            "day_of_week": self.day_of_week,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "reason": self.reason,
        }


class DoctorLeave(db.Model):
    """Specific date range on which doctor is unavailable."""
    __tablename__ = "doctor_leaves"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(300), nullable=True)
    is_approved = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    doctor = db.relationship("Doctor", back_populates="leaves")

    def to_dict(self):
        return {
            "id": self.id,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "reason": self.reason,
        }
