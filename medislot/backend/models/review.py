from .database import db
from datetime import datetime, timezone


class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"),
                               unique=True, nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=True)
    doctor_rating = db.Column(db.Integer, nullable=True)    # 1-5
    hospital_rating = db.Column(db.Integer, nullable=True)  # 1-5
    comment = db.Column(db.Text, nullable=True)
    is_anonymous = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=True)
    is_reported = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    patient = db.relationship("Patient", back_populates="reviews")
    appointment = db.relationship("Appointment", back_populates="review")
    doctor = db.relationship("Doctor", back_populates="reviews")
    hospital = db.relationship("Hospital", back_populates="reviews")

    def to_dict(self):
        from .user import User
        user = User.query.get(self.patient.user_id) if self.patient else None
        return {
            "id": self.id,
            "patient_name": f"{user.first_name} {user.last_name}" if (
                user and not self.is_anonymous) else "Anonymous",
            "doctor_rating": self.doctor_rating,
            "hospital_rating": self.hospital_rating,
            "comment": self.comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
