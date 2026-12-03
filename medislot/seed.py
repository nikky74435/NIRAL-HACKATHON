"""
MediSlot Demo Seed Data
Creates realistic demo hospitals, departments, doctors, patients,
schedules and appointments.
ALL DEMO DATA - clearly marked as demo.
"""
import sys
import os
from datetime import date, timedelta, time
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt()

DEMO_HOSPITALS = [
    {
        "name": "Apollo Multispecialty Hospital [DEMO]",
        "slug": "apollo-multispecialty-demo",
        "hospital_type": "multispecialty",
        "description": "DEMO: A leading multispecialty hospital offering world-class healthcare services across all major medical specialities.",
        "address_line1": "21 Greams Road",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600006",
        "phone": "044-28290200",
        "email": "demo@apollohospital.demo",
        "established_year": 1983,
        "bed_count": 710,
        "overall_rating": 4.7,
        "total_reviews": 2340,
        "facilities": "ICU,Emergency,Pharmacy,Lab,Radiology,Canteen,Parking,Blood Bank",
        "working_hours_start": "00:00",
        "working_hours_end": "23:59",
        "working_days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "latitude": 13.0599,
        "longitude": 80.2486,
        "is_demo": True,
        "is_verified": True,
    },
    {
        "name": "Fortis Healthcare [DEMO]",
        "slug": "fortis-healthcare-demo",
        "hospital_type": "multispecialty",
        "description": "DEMO: Premier healthcare institution with state-of-the-art infrastructure and experienced medical professionals.",
        "address_line1": "Sector B, Pocket 1, Aruna Asaf Ali Marg",
        "city": "Delhi",
        "state": "Delhi",
        "pincode": "110070",
        "phone": "011-42776222",
        "email": "demo@fortis.demo",
        "established_year": 2001,
        "bed_count": 328,
        "overall_rating": 4.5,
        "total_reviews": 1876,
        "facilities": "ICU,Emergency,Pharmacy,Lab,MRI,CT Scan,Parking,Canteen",
        "working_hours_start": "00:00",
        "working_hours_end": "23:59",
        "working_days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "latitude": 28.5245,
        "longitude": 77.1855,
        "is_demo": True,
        "is_verified": True,
    },
    {
        "name": "Manipal Hospital [DEMO]",
        "slug": "manipal-hospital-demo",
        "hospital_type": "multispecialty",
        "description": "DEMO: One of India's most trusted hospital chains with advanced technology and compassionate care.",
        "address_line1": "98 HAL Airport Road",
        "city": "Bangalore",
        "state": "Karnataka",
        "pincode": "560017",
        "phone": "080-25024444",
        "email": "demo@manipal.demo",
        "established_year": 1991,
        "bed_count": 650,
        "overall_rating": 4.6,
        "total_reviews": 3120,
        "facilities": "ICU,Emergency,Pharmacy,Lab,PET-CT,Robotics,Parking,Blood Bank",
        "working_hours_start": "00:00",
        "working_hours_end": "23:59",
        "working_days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "latitude": 12.9630,
        "longitude": 77.6395,
        "is_demo": True,
        "is_verified": True,
    },
    {
        "name": "Kokilaben Dhirubhai Ambani Hospital [DEMO]",
        "slug": "kokilaben-hospital-demo",
        "hospital_type": "multispecialty",
        "description": "DEMO: Ultra-modern quaternary care hospital equipped with cutting-edge technology and finest specialists.",
        "address_line1": "Rao Saheb Achutrao Patwardhan Marg, Four Bungalows",
        "city": "Mumbai",
        "state": "Maharashtra",
        "pincode": "400053",
        "phone": "022-30999999",
        "email": "demo@kokilaben.demo",
        "established_year": 2009,
        "bed_count": 750,
        "overall_rating": 4.8,
        "total_reviews": 4200,
        "facilities": "ICU,Emergency,Pharmacy,Lab,PET-CT,Gamma Knife,Da Vinci Robot,Parking",
        "working_hours_start": "00:00",
        "working_hours_end": "23:59",
        "working_days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "latitude": 19.1123,
        "longitude": 72.8366,
        "is_demo": True,
        "is_verified": True,
    },
    {
        "name": "AIIMS New Delhi [DEMO]",
        "slug": "aiims-delhi-demo",
        "hospital_type": "government",
        "description": "DEMO: Premier government medical institution providing affordable, high-quality healthcare to all patients.",
        "address_line1": "Sri Aurobindo Marg, Ansari Nagar",
        "city": "Delhi",
        "state": "Delhi",
        "pincode": "110029",
        "phone": "011-26588500",
        "email": "demo@aiims.demo",
        "established_year": 1956,
        "bed_count": 2478,
        "overall_rating": 4.4,
        "total_reviews": 8900,
        "facilities": "ICU,Emergency,Pharmacy,Lab,Research,Teaching,Blood Bank,Trauma Center",
        "working_hours_start": "00:00",
        "working_hours_end": "23:59",
        "working_days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "latitude": 28.5672,
        "longitude": 77.2100,
        "is_demo": True,
        "is_verified": True,
    },
]

DEMO_DEPARTMENTS = [
    {"name": "Cardiology", "slug": "cardiology", "icon": "❤️",
     "description": "Expert care for heart and cardiovascular conditions"},
    {"name": "Dermatology", "slug": "dermatology", "icon": "🧴",
     "description": "Comprehensive skin, hair and nail treatment"},
    {"name": "Neurology", "slug": "neurology", "icon": "🧠",
     "description": "Brain, spine and nervous system disorders"},
    {"name": "Orthopaedics", "slug": "orthopaedics", "icon": "🦴",
     "description": "Bone, joint and sports injury care"},
    {"name": "Paediatrics", "slug": "paediatrics", "icon": "👶",
     "description": "Comprehensive child health care"},
    {"name": "General Medicine", "slug": "general-medicine", "icon": "🩺",
     "description": "Primary care and internal medicine"},
    {"name": "Ophthalmology", "slug": "ophthalmology", "icon": "👁️",
     "description": "Eye care and vision correction"},
    {"name": "ENT", "slug": "ent", "icon": "👂",
     "description": "Ear, nose and throat treatment"},
    {"name": "Gynaecology", "slug": "gynaecology", "icon": "🏥",
     "description": "Women reproductive and maternal health"},
    {"name": "Oncology", "slug": "oncology", "icon": "🎗️",
     "description": "Cancer treatment and chemotherapy"},
]

DEMO_DOCTORS = [
    {
        "first_name": "Rajesh", "last_name": "Sharma",
        "email": "dr.rajesh.sharma@demo.com", "mobile": "9000000001",
        "speciality": "Cardiology", "speciality_slug": "cardiology",
        "experience_years": 18, "consultation_fee": 800.0,
        "bio": "DEMO: Renowned cardiologist with expertise in interventional cardiology and cardiac surgery.",
        "languages": "Hindi,English,Tamil",
        "qualifications": [{"degree": "MBBS", "institution": "AIIMS Delhi"},
                           {"degree": "MD (Cardiology)", "institution": "PGIMER Chandigarh"},
                           {"degree": "DM (Cardiology)", "institution": "AIIMS Delhi"}],
        "hospital_index": 0,  # Apollo
        "dept_slug": "cardiology",
        "schedule": [
            {"day_of_week": 0, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 1, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 2, "start": "14:00", "end": "18:00", "duration": 15},
            {"day_of_week": 3, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 4, "start": "09:00", "end": "13:00", "duration": 15},
        ],
        "breaks": [{"day": None, "start": "13:00", "end": "14:00"}],
        "overall_rating": 4.8, "total_reviews": 342,
    },
    {
        "first_name": "Priya", "last_name": "Nair",
        "email": "dr.priya.nair@demo.com", "mobile": "9000000002",
        "speciality": "Dermatology", "speciality_slug": "dermatology",
        "experience_years": 12, "consultation_fee": 600.0,
        "bio": "DEMO: Expert dermatologist specialising in cosmetic dermatology and skin disorders.",
        "languages": "English,Malayalam,Hindi",
        "qualifications": [{"degree": "MBBS", "institution": "JIPMER Puducherry"},
                           {"degree": "MD (Dermatology)", "institution": "CMC Vellore"}],
        "hospital_index": 0,  # Apollo
        "dept_slug": "dermatology",
        "schedule": [
            {"day_of_week": 0, "start": "10:00", "end": "14:00", "duration": 20},
            {"day_of_week": 2, "start": "10:00", "end": "14:00", "duration": 20},
            {"day_of_week": 4, "start": "10:00", "end": "14:00", "duration": 20},
            {"day_of_week": 5, "start": "09:00", "end": "12:00", "duration": 20},
        ],
        "breaks": [],
        "overall_rating": 4.6, "total_reviews": 215,
    },
    {
        "first_name": "Arjun", "last_name": "Mehta",
        "email": "dr.arjun.mehta@demo.com", "mobile": "9000000003",
        "speciality": "Neurology", "speciality_slug": "neurology",
        "experience_years": 22, "consultation_fee": 1000.0,
        "bio": "DEMO: Senior neurologist with expertise in stroke management and epilepsy treatment.",
        "languages": "Hindi,English,Gujarati",
        "qualifications": [{"degree": "MBBS", "institution": "AIIMS Delhi"},
                           {"degree": "MD (Medicine)", "institution": "AIIMS Delhi"},
                           {"degree": "DM (Neurology)", "institution": "NIMHANS Bangalore"}],
        "hospital_index": 1,  # Fortis
        "dept_slug": "neurology",
        "schedule": [
            {"day_of_week": 1, "start": "09:00", "end": "13:00", "duration": 20},
            {"day_of_week": 3, "start": "09:00", "end": "13:00", "duration": 20},
            {"day_of_week": 5, "start": "10:00", "end": "14:00", "duration": 20},
        ],
        "breaks": [{"day": None, "start": "11:00", "end": "11:30"}],
        "overall_rating": 4.9, "total_reviews": 456,
    },
    {
        "first_name": "Sunita", "last_name": "Reddy",
        "email": "dr.sunita.reddy@demo.com", "mobile": "9000000004",
        "speciality": "Orthopaedics", "speciality_slug": "orthopaedics",
        "experience_years": 15, "consultation_fee": 700.0,
        "bio": "DEMO: Orthopaedic surgeon specialising in joint replacement and sports medicine.",
        "languages": "Telugu,Hindi,English",
        "qualifications": [{"degree": "MBBS", "institution": "Osmania Medical College"},
                           {"degree": "MS (Orthopaedics)", "institution": "AIIMS Hyderabad"}],
        "hospital_index": 2,  # Manipal
        "dept_slug": "orthopaedics",
        "schedule": [
            {"day_of_week": 0, "start": "09:00", "end": "12:00", "duration": 15},
            {"day_of_week": 2, "start": "09:00", "end": "12:00", "duration": 15},
            {"day_of_week": 4, "start": "09:00", "end": "12:00", "duration": 15},
            {"day_of_week": 1, "start": "14:00", "end": "17:00", "duration": 15},
            {"day_of_week": 3, "start": "14:00", "end": "17:00", "duration": 15},
        ],
        "breaks": [],
        "overall_rating": 4.7, "total_reviews": 288,
    },
    {
        "first_name": "Vikram", "last_name": "Patel",
        "email": "dr.vikram.patel@demo.com", "mobile": "9000000005",
        "speciality": "Paediatrics", "speciality_slug": "paediatrics",
        "experience_years": 10, "consultation_fee": 500.0,
        "bio": "DEMO: Dedicated paediatrician with special interest in neonatal care and child nutrition.",
        "languages": "Gujarati,Hindi,English",
        "qualifications": [{"degree": "MBBS", "institution": "BJ Medical College Ahmedabad"},
                           {"degree": "MD (Paediatrics)", "institution": "AIIMS Delhi"}],
        "hospital_index": 2,  # Manipal
        "dept_slug": "paediatrics",
        "schedule": [
            {"day_of_week": 0, "start": "10:00", "end": "14:00", "duration": 15},
            {"day_of_week": 1, "start": "10:00", "end": "14:00", "duration": 15},
            {"day_of_week": 2, "start": "10:00", "end": "14:00", "duration": 15},
            {"day_of_week": 3, "start": "10:00", "end": "14:00", "duration": 15},
            {"day_of_week": 4, "start": "10:00", "end": "14:00", "duration": 15},
        ],
        "breaks": [{"day": None, "start": "12:00", "end": "12:30"}],
        "overall_rating": 4.8, "total_reviews": 190,
    },
    {
        "first_name": "Meera", "last_name": "Krishnamurthy",
        "email": "dr.meera.k@demo.com", "mobile": "9000000006",
        "speciality": "Gynaecology", "speciality_slug": "gynaecology",
        "experience_years": 20, "consultation_fee": 750.0,
        "bio": "DEMO: Experienced gynaecologist and obstetrician with expertise in high-risk pregnancy.",
        "languages": "Tamil,Kannada,English,Hindi",
        "qualifications": [{"degree": "MBBS", "institution": "Madras Medical College"},
                           {"degree": "MS (Obstetrics & Gynaecology)", "institution": "JIPMER"}],
        "hospital_index": 3,  # Kokilaben
        "dept_slug": "gynaecology",
        "schedule": [
            {"day_of_week": 0, "start": "09:00", "end": "13:00", "duration": 20},
            {"day_of_week": 2, "start": "09:00", "end": "13:00", "duration": 20},
            {"day_of_week": 4, "start": "09:00", "end": "13:00", "duration": 20},
            {"day_of_week": 5, "start": "10:00", "end": "13:00", "duration": 20},
        ],
        "breaks": [],
        "overall_rating": 4.9, "total_reviews": 512,
    },
    {
        "first_name": "Ravi", "last_name": "Shankar",
        "email": "dr.ravi.shankar@demo.com", "mobile": "9000000007",
        "speciality": "Oncology", "speciality_slug": "oncology",
        "experience_years": 25, "consultation_fee": 1200.0,
        "bio": "DEMO: Senior oncologist with expertise in breast cancer, lung cancer and GI malignancies.",
        "languages": "Hindi,English,Punjabi",
        "qualifications": [{"degree": "MBBS", "institution": "PGIMER Chandigarh"},
                           {"degree": "MD (Medicine)", "institution": "PGIMER"},
                           {"degree": "DM (Oncology)", "institution": "Tata Memorial Centre"}],
        "hospital_index": 3,  # Kokilaben
        "dept_slug": "oncology",
        "schedule": [
            {"day_of_week": 1, "start": "10:00", "end": "14:00", "duration": 30},
            {"day_of_week": 3, "start": "10:00", "end": "14:00", "duration": 30},
            {"day_of_week": 5, "start": "10:00", "end": "13:00", "duration": 30},
        ],
        "breaks": [],
        "overall_rating": 4.8, "total_reviews": 234,
    },
    {
        "first_name": "Ananya", "last_name": "Bose",
        "email": "dr.ananya.bose@demo.com", "mobile": "9000000008",
        "speciality": "General Medicine", "speciality_slug": "general-medicine",
        "experience_years": 8, "consultation_fee": 400.0,
        "bio": "DEMO: General physician with special interest in diabetes management and preventive medicine.",
        "languages": "Bengali,Hindi,English",
        "qualifications": [{"degree": "MBBS", "institution": "RG Kar Medical College"},
                           {"degree": "MD (Internal Medicine)", "institution": "IPGMER Kolkata"}],
        "hospital_index": 4,  # AIIMS
        "dept_slug": "general-medicine",
        "schedule": [
            {"day_of_week": 0, "start": "08:00", "end": "14:00", "duration": 10},
            {"day_of_week": 1, "start": "08:00", "end": "14:00", "duration": 10},
            {"day_of_week": 2, "start": "08:00", "end": "14:00", "duration": 10},
            {"day_of_week": 3, "start": "08:00", "end": "14:00", "duration": 10},
            {"day_of_week": 4, "start": "08:00", "end": "14:00", "duration": 10},
        ],
        "breaks": [{"day": None, "start": "10:00", "end": "10:30"},
                   {"day": None, "start": "12:00", "end": "12:30"}],
        "overall_rating": 4.5, "total_reviews": 678,
    },
    {
        "first_name": "Suresh", "last_name": "Kumar",
        "email": "dr.suresh.kumar@demo.com", "mobile": "9000000009",
        "speciality": "ENT", "speciality_slug": "ent",
        "experience_years": 14, "consultation_fee": 550.0,
        "bio": "DEMO: Experienced ENT surgeon specialising in cochlear implants, sinus surgery and head-neck cancers.",
        "languages": "Hindi,Tamil,English",
        "qualifications": [{"degree": "MBBS", "institution": "Kasturba Medical College"},
                           {"degree": "MS (ENT)", "institution": "AIMS Kochi"}],
        "hospital_index": 0,  # Apollo
        "dept_slug": "ent",
        "schedule": [
            {"day_of_week": 1, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 3, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 5, "start": "09:00", "end": "12:00", "duration": 15},
        ],
        "breaks": [],
        "overall_rating": 4.6, "total_reviews": 143,
    },
    {
        "first_name": "Deepika", "last_name": "Verma",
        "email": "dr.deepika.verma@demo.com", "mobile": "9000000010",
        "speciality": "Ophthalmology", "speciality_slug": "ophthalmology",
        "experience_years": 11, "consultation_fee": 600.0,
        "bio": "DEMO: Ophthalmic surgeon specialising in LASIK, cataract surgery and retinal diseases.",
        "languages": "Hindi,English,Marathi",
        "qualifications": [{"degree": "MBBS", "institution": "Grant Medical College Mumbai"},
                           {"degree": "MS (Ophthalmology)", "institution": "LV Prasad Eye Institute"}],
        "hospital_index": 1,  # Fortis
        "dept_slug": "ophthalmology",
        "schedule": [
            {"day_of_week": 0, "start": "10:00", "end": "14:00", "duration": 15},
            {"day_of_week": 2, "start": "10:00", "end": "14:00", "duration": 15},
            {"day_of_week": 4, "start": "10:00", "end": "14:00", "duration": 15},
        ],
        "breaks": [],
        "overall_rating": 4.7, "total_reviews": 198,
    },
    {
        "first_name": "Kartik", "last_name": "Iyer",
        "email": "dr.kartik.iyer@demo.com", "mobile": "9000000011",
        "speciality": "Cardiology", "speciality_slug": "cardiology",
        "experience_years": 16, "consultation_fee": 900.0,
        "bio": "DEMO: Interventional cardiologist specialising in complex coronary procedures and structural heart disease.",
        "languages": "Tamil,English,Hindi",
        "qualifications": [{"degree": "MBBS", "institution": "Madras Medical College"},
                           {"degree": "MD (Cardiology)", "institution": "Apollo Hospital"},
                           {"degree": "Fellowship (Interventional)", "institution": "Cleveland Clinic"}],
        "hospital_index": 2,  # Manipal
        "dept_slug": "cardiology",
        "schedule": [
            {"day_of_week": 0, "start": "14:00", "end": "18:00", "duration": 20},
            {"day_of_week": 2, "start": "14:00", "end": "18:00", "duration": 20},
            {"day_of_week": 4, "start": "14:00", "end": "18:00", "duration": 20},
        ],
        "breaks": [],
        "overall_rating": 4.8, "total_reviews": 276,
    },
    {
        "first_name": "Nalini", "last_name": "Chandra",
        "email": "dr.nalini.chandra@demo.com", "mobile": "9000000012",
        "speciality": "Paediatrics", "speciality_slug": "paediatrics",
        "experience_years": 9, "consultation_fee": 450.0,
        "bio": "DEMO: Paediatric specialist with expertise in childhood immunisation and developmental paediatrics.",
        "languages": "Kannada,English,Hindi",
        "qualifications": [{"degree": "MBBS", "institution": "MS Ramaiah Medical College"},
                           {"degree": "DCH", "institution": "NIMHANS"},
                           {"degree": "MD (Paediatrics)", "institution": "St Johns Medical College"}],
        "hospital_index": 4,  # AIIMS
        "dept_slug": "paediatrics",
        "schedule": [
            {"day_of_week": 0, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 1, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 3, "start": "09:00", "end": "13:00", "duration": 15},
            {"day_of_week": 5, "start": "09:00", "end": "12:00", "duration": 15},
        ],
        "breaks": [],
        "overall_rating": 4.6, "total_reviews": 123,
    },
]


def seed_all(app):
    with app.app_context():
        from backend.models.database import db
        from backend.models.user import User, UserRole
        from backend.models.patient import Patient, Gender, BloodGroup
        from backend.models.hospital import Hospital, HospitalType
        from backend.models.department import Department
        from backend.models.doctor import Doctor, DoctorQualification, DoctorHospitalAssignment
        from backend.models.schedule import DoctorSchedule, DoctorBreak
        from backend.models.appointment import (
            Appointment, AppointmentSlot, SlotStatus, AppointmentStatus
        )
        from backend.models.payment import Payment, PaymentStatus, PaymentMethod
        from backend.models.queue import QueueToken
        from backend.models.review import Review

        print("Creating accounts...")

        # ── Super Admin ──────────────────────────────────────────────────────
        super_admin = User(
            email="superadmin@medislot.demo",
            mobile="9999999999",
            password_hash=bcrypt.generate_password_hash("Admin@123").decode("utf-8"),
            role=UserRole.SUPER_ADMIN,
            first_name="Super",
            last_name="Admin",
            is_active=True,
            is_verified=True,
            email_verified=True,
        )
        db.session.add(super_admin)

        # ── Patient accounts ─────────────────────────────────────────────────
        patients_data = [
            {"email": "patient1@medislot.demo", "mobile": "8000000001",
             "first": "Rahul", "last": "Gupta", "dob": date(1990, 5, 15),
             "gender": Gender.MALE, "blood": BloodGroup.B_POS,
             "city": "Delhi", "state": "Delhi", "pincode": "110001"},
            {"email": "patient2@medislot.demo", "mobile": "8000000002",
             "first": "Sneha", "last": "Singh", "dob": date(1995, 8, 22),
             "gender": Gender.FEMALE, "blood": BloodGroup.O_POS,
             "city": "Mumbai", "state": "Maharashtra", "pincode": "400001"},
        ]

        patient_records = []
        for pd in patients_data:
            u = User(
                email=pd["email"],
                mobile=pd["mobile"],
                password_hash=bcrypt.generate_password_hash("Patient@123").decode("utf-8"),
                role=UserRole.PATIENT,
                first_name=pd["first"],
                last_name=pd["last"],
                is_active=True,
                is_verified=True,
                email_verified=True,
            )
            db.session.add(u)
            db.session.flush()

            p = Patient(
                user_id=u.id,
                date_of_birth=pd["dob"],
                gender=pd["gender"],
                blood_group=pd["blood"],
                city=pd["city"],
                state=pd["state"],
                pincode=pd["pincode"],
            )
            db.session.add(p)
            db.session.flush()
            patient_records.append(p)

        db.session.commit()
        print("✅ User accounts created.")

        # ── Hospital admin accounts ──────────────────────────────────────────
        hospital_admin_users = []
        for i, h_data in enumerate(DEMO_HOSPITALS):
            admin_u = User(
                email=f"admin.hospital{i + 1}@medislot.demo",
                mobile=f"700000000{i + 1}",
                password_hash=bcrypt.generate_password_hash("HAdmin@123").decode("utf-8"),
                role=UserRole.HOSPITAL_ADMIN,
                first_name=f"Admin",
                last_name=f"Hospital{i + 1}",
                is_active=True,
                is_verified=True,
                email_verified=True,
            )
            db.session.add(admin_u)
            hospital_admin_users.append(admin_u)

        db.session.flush()

        # ── Hospitals ────────────────────────────────────────────────────────
        print("Creating hospitals...")
        hospital_records = []
        for i, h_data in enumerate(DEMO_HOSPITALS):
            h = Hospital(
                name=h_data["name"],
                slug=h_data["slug"],
                hospital_type=HospitalType(h_data["hospital_type"]),
                description=h_data["description"],
                address_line1=h_data["address_line1"],
                city=h_data["city"],
                state=h_data["state"],
                pincode=h_data["pincode"],
                phone=h_data["phone"],
                email=h_data["email"],
                established_year=h_data["established_year"],
                bed_count=h_data["bed_count"],
                overall_rating=h_data["overall_rating"],
                total_reviews=h_data["total_reviews"],
                facilities=h_data["facilities"],
                working_hours_start=h_data["working_hours_start"],
                working_hours_end=h_data["working_hours_end"],
                working_days=h_data["working_days"],
                latitude=h_data.get("latitude"),
                longitude=h_data.get("longitude"),
                is_demo=True,
                is_verified=True,
                is_active=True,
                admin_user_id=hospital_admin_users[i].id,
            )
            db.session.add(h)
            hospital_records.append(h)

        db.session.flush()

        # ── Departments ──────────────────────────────────────────────────────
        print("Creating departments...")
        dept_map = {}  # (hospital_id, slug) -> Department
        for hospital in hospital_records:
            for d_data in DEMO_DEPARTMENTS:
                dept = Department(
                    hospital_id=hospital.id,
                    name=d_data["name"],
                    slug=d_data["slug"],
                    description=d_data["description"],
                    icon=d_data["icon"],
                    is_active=True,
                )
                db.session.add(dept)
                db.session.flush()
                dept_map[(hospital.id, d_data["slug"])] = dept

        # ── Doctors ──────────────────────────────────────────────────────────
        print("Creating doctors...")
        doctor_records = []
        for d_data in DEMO_DOCTORS:
            # Doctor user account
            doc_user = User(
                email=d_data["email"],
                mobile=d_data["mobile"],
                password_hash=bcrypt.generate_password_hash("Doctor@123").decode("utf-8"),
                role=UserRole.DOCTOR,
                first_name=d_data["first_name"],
                last_name=d_data["last_name"],
                is_active=True,
                is_verified=True,
                email_verified=True,
            )
            db.session.add(doc_user)
            db.session.flush()

            doctor = Doctor(
                user_id=doc_user.id,
                speciality=d_data["speciality"],
                speciality_slug=d_data["speciality_slug"],
                bio=d_data["bio"],
                experience_years=d_data["experience_years"],
                consultation_fee=d_data["consultation_fee"],
                languages=d_data["languages"],
                overall_rating=d_data["overall_rating"],
                total_reviews=d_data["total_reviews"],
                is_active=True,
                is_verified=True,
                is_demo=True,
                is_accepting_appointments=True,
            )
            db.session.add(doctor)
            db.session.flush()

            # Qualifications
            for q_data in d_data["qualifications"]:
                qual = DoctorQualification(
                    doctor_id=doctor.id,
                    degree=q_data["degree"],
                    institution=q_data.get("institution"),
                )
                db.session.add(qual)

            # Hospital assignment
            hospital = hospital_records[d_data["hospital_index"]]
            dept = dept_map.get((hospital.id, d_data["dept_slug"]))

            assignment = DoctorHospitalAssignment(
                doctor_id=doctor.id,
                hospital_id=hospital.id,
                department_id=dept.id if dept else None,
                is_active=True,
                is_primary=True,
            )
            db.session.add(assignment)

            # Schedules
            for sched in d_data["schedule"]:
                s = DoctorSchedule(
                    doctor_id=doctor.id,
                    hospital_id=hospital.id,
                    day_of_week=sched["day_of_week"],
                    start_time=sched["start"],
                    end_time=sched["end"],
                    slot_duration_minutes=sched["duration"],
                    is_active=True,
                )
                db.session.add(s)

            # Breaks
            for brk in d_data.get("breaks", []):
                b = DoctorBreak(
                    doctor_id=doctor.id,
                    hospital_id=hospital.id,
                    day_of_week=brk.get("day"),
                    start_time=brk["start"],
                    end_time=brk["end"],
                    is_active=True,
                )
                db.session.add(b)

            doctor_records.append((doctor, hospital, dept))

        db.session.commit()
        print("✅ Doctors created.")

        # ── Pre-generate slots for next 14 days ──────────────────────────────
        print("Generating appointment slots...")
        from backend.utils.slot_engine import generate_slots_for_date
        today = date.today()
        for doctor, hospital, dept in doctor_records:
            for i in range(14):
                d = today + timedelta(days=i)
                generate_slots_for_date(doctor.id, hospital.id, d)

        print("✅ Slots generated.")

        # ── Sample appointments ───────────────────────────────────────────────
        print("Creating sample appointments...")
        import uuid

        # First appointment: Patient 1 with Doctor 0 (Cardiology, Apollo)
        doctor0, hospital0, dept0 = doctor_records[0]
        p1 = patient_records[0]

        # Find an available slot for tomorrow
        tomorrow = today + timedelta(days=1)
        slot = AppointmentSlot.query.filter_by(
            doctor_id=doctor0.id,
            hospital_id=hospital0.id,
            slot_date=tomorrow,
            status=SlotStatus.AVAILABLE
        ).first()

        if slot:
            slot.status = SlotStatus.BOOKED
            appt1 = Appointment(
                appointment_id="MS" + uuid.uuid4().hex[:8].upper(),
                patient_id=p1.id,
                doctor_id=doctor0.id,
                hospital_id=hospital0.id,
                department_id=dept0.id if dept0 else None,
                slot_id=slot.id,
                patient_name=f"{p1.user.first_name} {p1.user.last_name}",
                patient_age=33,
                patient_gender="male",
                patient_mobile=p1.user.mobile or "9876543210",
                patient_email=p1.user.email,
                reason_for_visit="Routine cardiac checkup",
                consultation_fee=800.0,
                payment_required=True,
                status=AppointmentStatus.CONFIRMED,
            )
            db.session.add(appt1)
            db.session.flush()

            payment1 = Payment(
                appointment_id=appt1.id,
                amount=800.0,
                method=PaymentMethod.ONLINE,
                status=PaymentStatus.PENDING,
            )
            db.session.add(payment1)

            token1 = QueueToken(
                appointment_id=appt1.id,
                token_number=1,
                doctor_id=doctor0.id,
                hospital_id=hospital0.id,
                queue_date=tomorrow,
                status="waiting",
            )
            db.session.add(token1)

        # Second appointment: Patient 2 with Doctor 2 (Neurology, Fortis)
        doctor2, hospital1, dept1 = doctor_records[2]
        p2 = patient_records[1]

        day_after = today + timedelta(days=2)
        slot2 = AppointmentSlot.query.filter_by(
            doctor_id=doctor2.id,
            hospital_id=hospital1.id,
            slot_date=day_after,
            status=SlotStatus.AVAILABLE
        ).first()

        if slot2:
            slot2.status = SlotStatus.BOOKED
            appt2 = Appointment(
                appointment_id="MS" + uuid.uuid4().hex[:8].upper(),
                patient_id=p2.id,
                doctor_id=doctor2.id,
                hospital_id=hospital1.id,
                department_id=dept1.id if dept1 else None,
                slot_id=slot2.id,
                patient_name=f"{p2.user.first_name} {p2.user.last_name}",
                patient_age=28,
                patient_gender="female",
                patient_mobile=p2.user.mobile or "9876543211",
                patient_email=p2.user.email,
                reason_for_visit="Persistent headache and dizziness",
                consultation_fee=1000.0,
                payment_required=True,
                status=AppointmentStatus.CONFIRMED,
            )
            db.session.add(appt2)
            db.session.flush()

            payment2 = Payment(
                appointment_id=appt2.id,
                amount=1000.0,
                method=PaymentMethod.PAY_AT_HOSPITAL,
                status=PaymentStatus.PENDING,
            )
            db.session.add(payment2)

            token2 = QueueToken(
                appointment_id=appt2.id,
                token_number=1,
                doctor_id=doctor2.id,
                hospital_id=hospital1.id,
                queue_date=day_after,
                status="waiting",
            )
            db.session.add(token2)

        # Past completed appointment with review
        past_slot = AppointmentSlot.query.filter_by(
            doctor_id=doctor0.id,
            hospital_id=hospital0.id,
        ).filter(AppointmentSlot.slot_date < today).first()

        if not past_slot:
            # Create a past slot manually
            past_date = today - timedelta(days=5)
            past_slot = AppointmentSlot(
                doctor_id=doctor0.id,
                hospital_id=hospital0.id,
                slot_date=past_date,
                start_time="10:00",
                end_time="10:15",
                status=SlotStatus.BOOKED,
            )
            db.session.add(past_slot)
            db.session.flush()

        past_appt = Appointment(
            appointment_id="MS" + uuid.uuid4().hex[:8].upper(),
            patient_id=p1.id,
            doctor_id=doctor0.id,
            hospital_id=hospital0.id,
            department_id=dept0.id if dept0 else None,
            slot_id=past_slot.id,
            patient_name=f"{p1.user.first_name} {p1.user.last_name}",
            patient_age=33,
            patient_gender="male",
            patient_mobile=p1.user.mobile or "9876543210",
            patient_email=p1.user.email,
            reason_for_visit="Follow-up appointment",
            consultation_fee=800.0,
            payment_required=True,
            status=AppointmentStatus.COMPLETED,
            doctor_notes="Patient is recovering well. Continue medications.",
        )
        db.session.add(past_appt)
        db.session.flush()

        past_payment = Payment(
            appointment_id=past_appt.id,
            amount=800.0,
            method=PaymentMethod.ONLINE,
            status=PaymentStatus.PAID,
        )
        db.session.add(past_payment)

        past_token = QueueToken(
            appointment_id=past_appt.id,
            token_number=3,
            doctor_id=doctor0.id,
            hospital_id=hospital0.id,
            queue_date=past_slot.slot_date,
            status="completed",
        )
        db.session.add(past_token)
        db.session.flush()

        # Review for past appointment
        review = Review(
            patient_id=p1.id,
            appointment_id=past_appt.id,
            doctor_id=doctor0.id,
            hospital_id=hospital0.id,
            doctor_rating=5,
            hospital_rating=4,
            comment="Excellent doctor! Very thorough examination and clear explanation of condition.",
            is_approved=True,
        )
        db.session.add(review)

        db.session.commit()
        print("✅ Sample appointments created.")
        print("\n" + "="*60)
        print("🎉 DEMO DATA SEEDED SUCCESSFULLY!")
        print("="*60)
        print("\n📋 TEST ACCOUNTS:")
        print("  Super Admin:     superadmin@medislot.demo  / Admin@123")
        print("  Patient 1:       patient1@medislot.demo    / Patient@123")
        print("  Patient 2:       patient2@medislot.demo    / Patient@123")
        print("  Doctor:          dr.rajesh.sharma@demo.com / Doctor@123")
        print("  Hospital Admin:  admin.hospital1@medislot.demo / HAdmin@123")
        print("\n  All demo data is clearly marked as DEMO.")
        print("  Do not use as real healthcare provider information.")
        print("="*60 + "\n")


if __name__ == "__main__":
    from app import app
    seed_all(app)
