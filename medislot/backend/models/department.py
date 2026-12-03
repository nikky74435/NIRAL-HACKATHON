from .database import db
from datetime import datetime, timezone


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(100), nullable=True)  # icon class name
    color = db.Column(db.String(20), nullable=True)  # hex color
    floor = db.Column(db.String(50), nullable=True)
    room_number = db.Column(db.String(50), nullable=True)
    contact_extension = db.Column(db.String(20), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    display_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    hospital = db.relationship("Hospital", back_populates="departments")
    doctor_assignments = db.relationship("DoctorHospitalAssignment", back_populates="department", lazy="dynamic")
    appointments = db.relationship("Appointment", back_populates="department", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "hospital_id": self.hospital_id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "icon": self.icon,
            "color": self.color,
            "floor": self.floor,
            "is_active": self.is_active,
        }


# Global speciality catalogue (platform-wide, not hospital-specific)
SPECIALITIES = [
    {"slug": "cardiology", "name": "Cardiology", "icon": "❤️",
     "description": "Heart and cardiovascular system care"},
    {"slug": "dermatology", "name": "Dermatology", "icon": "🧴",
     "description": "Skin, hair and nail conditions"},
    {"slug": "neurology", "name": "Neurology", "icon": "🧠",
     "description": "Brain and nervous system disorders"},
    {"slug": "orthopaedics", "name": "Orthopaedics", "icon": "🦴",
     "description": "Bones, joints and musculoskeletal system"},
    {"slug": "paediatrics", "name": "Paediatrics", "icon": "👶",
     "description": "Child health and development"},
    {"slug": "general-medicine", "name": "General Medicine", "icon": "🩺",
     "description": "Primary care and general health"},
    {"slug": "general-surgery", "name": "General Surgery", "icon": "🔬",
     "description": "Surgical procedures and operations"},
    {"slug": "ophthalmology", "name": "Ophthalmology", "icon": "👁️",
     "description": "Eye care and vision health"},
    {"slug": "ent", "name": "ENT", "icon": "👂",
     "description": "Ear, nose and throat care"},
    {"slug": "gynaecology", "name": "Gynaecology", "icon": "🏥",
     "description": "Women health and reproductive care"},
    {"slug": "dentistry", "name": "Dentistry", "icon": "🦷",
     "description": "Dental and oral health care"},
    {"slug": "oncology", "name": "Oncology", "icon": "🎗️",
     "description": "Cancer diagnosis and treatment"},
    {"slug": "urology", "name": "Urology", "icon": "🫀",
     "description": "Urinary tract and kidney care"},
    {"slug": "gastroenterology", "name": "Gastroenterology", "icon": "🫁",
     "description": "Digestive system and GI tract"},
    {"slug": "psychiatry", "name": "Psychiatry", "icon": "🧘",
     "description": "Mental health and behavioural disorders"},
    {"slug": "pulmonology", "name": "Pulmonology", "icon": "🫁",
     "description": "Respiratory system and lung care"},
    {"slug": "nephrology", "name": "Nephrology", "icon": "🫘",
     "description": "Kidney function and renal care"},
    {"slug": "endocrinology", "name": "Endocrinology", "icon": "⚗️",
     "description": "Hormones and metabolic disorders"},
]
