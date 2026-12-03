from .database import db
from datetime import datetime, timezone
import enum


class BloodGroup(enum.Enum):
    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    AB_POS = "AB+"
    AB_NEG = "AB-"
    O_POS = "O+"
    O_NEG = "O-"
    UNKNOWN = "Unknown"


class Gender(enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT = "prefer_not_to_say"


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.Enum(Gender), nullable=True)
    blood_group = db.Column(db.Enum(BloodGroup), nullable=True, default=BloodGroup.UNKNOWN)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    pincode = db.Column(db.String(10), nullable=True)
    emergency_contact_name = db.Column(db.String(200), nullable=True)
    emergency_contact_mobile = db.Column(db.String(20), nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    chronic_conditions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    user = db.relationship("User", back_populates="patient")
    family_members = db.relationship("FamilyMember", back_populates="patient",
                                     cascade="all, delete-orphan", lazy="dynamic")
    appointments = db.relationship("Appointment", back_populates="patient", lazy="dynamic",
                                   foreign_keys="Appointment.patient_id")
    medical_records = db.relationship("MedicalRecord", back_populates="patient", lazy="dynamic")
    reviews = db.relationship("Review", back_populates="patient", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "gender": self.gender.value if self.gender else None,
            "blood_group": self.blood_group.value if self.blood_group else None,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
        }


class FamilyMember(db.Model):
    __tablename__ = "family_members"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    relationship = db.Column(db.String(50), nullable=False)  # spouse, child, parent, sibling
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.Enum(Gender), nullable=True)
    blood_group = db.Column(db.Enum(BloodGroup), nullable=True)
    mobile = db.Column(db.String(20), nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    chronic_conditions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    patient = db.relationship("Patient", back_populates="family_members")
    appointments = db.relationship("Appointment", back_populates="family_member", lazy="dynamic",
                                   foreign_keys="Appointment.family_member_id")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "relationship": self.relationship,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "gender": self.gender.value if self.gender else None,
            "blood_group": self.blood_group.value if self.blood_group else None,
        }
