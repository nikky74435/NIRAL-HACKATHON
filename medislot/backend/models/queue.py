from .database import db
from datetime import datetime, timezone
from sqlalchemy import Index


class QueueToken(db.Model):
    __tablename__ = "queue_tokens"
    __table_args__ = (
        Index(
            "uq_queue_daily_number",
            "doctor_id", "hospital_id", "queue_date", "token_number",
            unique=True,
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"),
                               unique=True, nullable=False)
    token_number = db.Column(db.Integer, nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    queue_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(50), default="waiting")
    # waiting, called, in_consultation, completed, skipped, cancelled
    checked_in_at = db.Column(db.DateTime, nullable=True)
    called_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    estimated_wait_minutes = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    appointment = db.relationship("Appointment", back_populates="queue_token")
    doctor = db.relationship("Doctor")
    hospital = db.relationship("Hospital")

    def to_dict(self):
        return {
            "id": self.id,
            "token_number": self.token_number,
            "status": self.status,
            "queue_date": self.queue_date.isoformat(),
            "checked_in_at": self.checked_in_at.isoformat() if self.checked_in_at else None,
            "called_at": self.called_at.isoformat() if self.called_at else None,
            "estimated_wait_minutes": self.estimated_wait_minutes,
        }
