from .database import db
from datetime import datetime, timezone


class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    registration_number = db.Column(db.String(100), nullable=True)
    speciality = db.Column(db.String(200), nullable=False)
    speciality_slug = db.Column(db.String(200), nullable=False, index=True)
    sub_speciality = db.Column(db.String(200), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    experience_years = db.Column(db.Integer, default=0)
    languages = db.Column(db.String(300), nullable=True)  # comma-separated
    consultation_fee = db.Column(db.Float, default=0.0)
    online_consultation_fee = db.Column(db.Float, nullable=True)
    offers_online_consultation = db.Column(db.Boolean, default=False)
    overall_rating = db.Column(db.Float, default=0.0)
    total_reviews = db.Column(db.Integer, default=0)
    total_consultations = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    is_demo = db.Column(db.Boolean, default=False)
    is_accepting_appointments = db.Column(db.Boolean, default=True)
    profile_photo = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    user = db.relationship("User", back_populates="doctor")
    qualifications = db.relationship("DoctorQualification", back_populates="doctor",
                                     cascade="all, delete-orphan", lazy="dynamic")
    hospital_assignments = db.relationship("DoctorHospitalAssignment", back_populates="doctor", lazy="dynamic")
    schedules = db.relationship("DoctorSchedule", back_populates="doctor",
                                cascade="all, delete-orphan", lazy="dynamic")
    breaks = db.relationship("DoctorBreak", back_populates="doctor",
                             cascade="all, delete-orphan", lazy="dynamic")
    leaves = db.relationship("DoctorLeave", back_populates="doctor",
                             cascade="all, delete-orphan", lazy="dynamic")
    appointments = db.relationship("Appointment", back_populates="doctor", lazy="dynamic")
    reviews = db.relationship("Review", back_populates="doctor", lazy="dynamic")
    prescriptions = db.relationship("Prescription", back_populates="doctor", lazy="dynamic")

    def to_dict(self, include_schedule=False):
        from .user import User as UserModel
        user = UserModel.query.get(self.user_id)
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": f"Dr. {user.first_name} {user.last_name}" if user else "Dr. Unknown",
            "first_name": user.first_name if user else "",
            "last_name": user.last_name if user else "",
            "email": user.email if user else "",
            "speciality": self.speciality,
            "speciality_slug": self.speciality_slug,
            "sub_speciality": self.sub_speciality,
            "bio": self.bio,
            "experience_years": self.experience_years,
            "languages": self.languages,
            "consultation_fee": self.consultation_fee,
            "online_consultation_fee": self.online_consultation_fee,
            "offers_online_consultation": self.offers_online_consultation,
            "overall_rating": self.overall_rating,
            "total_reviews": self.total_reviews,
            "total_consultations": self.total_consultations,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "is_demo": self.is_demo,
            "is_accepting_appointments": self.is_accepting_appointments,
            "profile_photo": self.profile_photo,
            "qualifications": [q.to_dict() for q in self.qualifications.all()],
            "hospitals": [a.to_dict_hospital() for a in self.hospital_assignments.filter_by(is_active=True).all()],
        }
        return data


class DoctorQualification(db.Model):
    __tablename__ = "doctor_qualifications"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    degree = db.Column(db.String(200), nullable=False)
    institution = db.Column(db.String(300), nullable=True)
    year = db.Column(db.Integer, nullable=True)

    doctor = db.relationship("Doctor", back_populates="qualifications")

    def to_dict(self):
        return {
            "degree": self.degree,
            "institution": self.institution,
            "year": self.year,
        }


class DoctorHospitalAssignment(db.Model):
    __tablename__ = "doctor_hospital_assignments"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=True)
    consultation_fee_override = db.Column(db.Float, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    is_primary = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    doctor = db.relationship("Doctor", back_populates="hospital_assignments")
    hospital = db.relationship("Hospital", back_populates="doctor_assignments")
    department = db.relationship("Department", back_populates="doctor_assignments")

    def to_dict_hospital(self):
        return {
            "hospital_id": self.hospital_id,
            "hospital_name": self.hospital.name if self.hospital else None,
            "hospital_city": self.hospital.city if self.hospital else None,
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else None,
            "consultation_fee": self.consultation_fee_override or (
                self.doctor.consultation_fee if self.doctor else 0),
            "is_primary": self.is_primary,
        }
