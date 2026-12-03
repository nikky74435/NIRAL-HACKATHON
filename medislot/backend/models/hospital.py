from .database import db
from datetime import datetime, timezone
import enum


class HospitalType(enum.Enum):
    GOVERNMENT = "government"
    PRIVATE = "private"
    TRUST = "trust"
    CLINIC = "clinic"
    MULTISPECIALTY = "multispecialty"
    DIAGNOSTIC = "diagnostic"


class Hospital(db.Model):
    __tablename__ = "hospitals"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(300), nullable=False)
    slug = db.Column(db.String(300), unique=True, nullable=False, index=True)
    hospital_type = db.Column(db.Enum(HospitalType), default=HospitalType.PRIVATE)
    description = db.Column(db.Text, nullable=True)
    logo = db.Column(db.String(500), nullable=True)
    address_line1 = db.Column(db.String(500), nullable=False)
    address_line2 = db.Column(db.String(500), nullable=True)
    city = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False)
    pincode = db.Column(db.String(10), nullable=False, index=True)
    country = db.Column(db.String(100), default="India")
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    emergency_phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(255), nullable=True)
    website = db.Column(db.String(500), nullable=True)
    established_year = db.Column(db.Integer, nullable=True)
    bed_count = db.Column(db.Integer, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    is_demo = db.Column(db.Boolean, default=False)
    overall_rating = db.Column(db.Float, default=0.0)
    total_reviews = db.Column(db.Integer, default=0)
    facilities = db.Column(db.Text, nullable=True)  # JSON string list
    working_hours_start = db.Column(db.String(10), default="08:00")
    working_hours_end = db.Column(db.String(10), default="20:00")
    working_days = db.Column(db.String(100), default="Mon,Tue,Wed,Thu,Fri,Sat")
    registration_number = db.Column(db.String(100), nullable=True)
    accreditation = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Admin who manages this hospital
    admin_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    # Relationships
    images = db.relationship("HospitalImage", back_populates="hospital",
                             cascade="all, delete-orphan", lazy="dynamic")
    departments = db.relationship("Department", back_populates="hospital", lazy="dynamic")
    doctor_assignments = db.relationship("DoctorHospitalAssignment", back_populates="hospital", lazy="dynamic")
    appointments = db.relationship("Appointment", back_populates="hospital", lazy="dynamic")
    staff = db.relationship("HospitalStaff", back_populates="hospital", lazy="dynamic")
    reviews = db.relationship("Review", back_populates="hospital", lazy="dynamic")

    def to_dict(self, include_departments=False, include_doctors=False):
        data = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "hospital_type": self.hospital_type.value,
            "description": self.description,
            "logo": self.logo,
            "address_line1": self.address_line1,
            "address_line2": self.address_line2,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "phone": self.phone,
            "emergency_phone": self.emergency_phone,
            "email": self.email,
            "website": self.website,
            "established_year": self.established_year,
            "bed_count": self.bed_count,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "is_demo": self.is_demo,
            "overall_rating": self.overall_rating,
            "total_reviews": self.total_reviews,
            "facilities": self.facilities,
            "working_hours_start": self.working_hours_start,
            "working_hours_end": self.working_hours_end,
            "working_days": self.working_days,
            "accreditation": self.accreditation,
        }
        if include_departments:
            data["departments"] = [d.to_dict() for d in self.departments.filter_by(is_active=True).all()]
        return data


class HospitalImage(db.Model):
    __tablename__ = "hospital_images"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    image_url = db.Column(db.String(500), nullable=False)
    caption = db.Column(db.String(300), nullable=True)
    is_primary = db.Column(db.Boolean, default=False)
    display_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    hospital = db.relationship("Hospital", back_populates="images")


class HospitalStaff(db.Model):
    __tablename__ = "hospital_staff"

    id = db.Column(db.Integer, primary_key=True)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(100), nullable=False)  # receptionist, nurse, etc.
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    hospital = db.relationship("Hospital", back_populates="staff")
    user = db.relationship("User")
