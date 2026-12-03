"""
MediSlot - Hospital Appointment Booking Platform
Main Flask application entry point.
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, send_from_directory, redirect, url_for, request, abort, jsonify, session
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from dotenv import load_dotenv
from sqlalchemy import event
from urllib.parse import unquote, urlsplit

load_dotenv()

from backend.models.database import db
from backend.models.user import User
from backend.routes.auth import auth_bp, bcrypt as auth_bcrypt
from backend.routes.hospitals import hospitals_bp
from backend.routes.doctors import doctors_bp
from backend.routes.appointments import appointments_bp
from backend.routes.patient import patient_bp
from backend.routes.doctor_portal import doctor_portal_bp
from backend.routes.hospital_admin import hospital_admin_bp
from backend.routes.superadmin import superadmin_bp
from backend.routes.departments import departments_bp
from backend.routes.reviews import reviews_bp
from backend.routes.payments import payments_bp


def create_app():
    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static"
    )

    # Configuration
    app.config["ENVIRONMENT"] = os.environ.get("MEDISLOT_ENV", "development").lower()
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY must be set to a strong, unique value")
    app.config["SECRET_KEY"] = secret_key
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = app.config["ENVIRONMENT"] == "production"
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(os.path.dirname(__file__), 'medislot.db')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "connect_args": {"check_same_thread": False},  # SQLite specific
    }
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload
    app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")

    # Initialize extensions
    db.init_app(app)
    with app.app_context():
        if db.engine.dialect.name == "sqlite":
            def enable_sqlite_foreign_keys(connection, _connection_record):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

            event.listen(db.engine, "connect", enable_sqlite_foreign_keys)
    auth_bcrypt.init_app(app)
    allowed_origins = [
        origin.strip().rstrip("/")
        for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
        if origin.strip()
    ]
    for origin in allowed_origins:
        parsed_origin = urlsplit(origin)
        if (origin == "*" or "*" in origin or
                parsed_origin.scheme not in ("http", "https") or
                not parsed_origin.netloc or parsed_origin.path):
            raise RuntimeError(
                "CORS_ALLOWED_ORIGINS must contain explicit HTTP(S) origins without paths"
            )
    if allowed_origins:
        CORS(app, origins=allowed_origins, supports_credentials=True)

    @app.before_request
    def protect_state_changing_requests():
        if "csrf_token" not in session:
            import secrets
            session["csrf_token"] = secrets.token_urlsafe(32)
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return None
        if request.path.startswith("/static/"):
            return None
        if request.headers.get("X-CSRF-Token") is None:
            return jsonify({"error": "CSRF token required"}), 403

        csrf_token = session.get("csrf_token")
        import hmac
        request_token = request.headers.get("X-CSRF-Token", "")
        if not csrf_token or not hmac.compare_digest(request_token, csrf_token):
            return jsonify({"error": "Invalid CSRF token"}), 403

    # Login manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "serve_login"
    login_manager.session_protection = "strong"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(hospitals_bp)
    app.register_blueprint(doctors_bp)
    app.register_blueprint(appointments_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_portal_bp)
    app.register_blueprint(hospital_admin_bp)
    app.register_blueprint(superadmin_bp)
    app.register_blueprint(departments_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(payments_bp)

    # ─── Frontend Page Routes ─────────────────────────────────────────────────

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/login")
    def serve_login():
        if current_user.is_authenticated:
            return _redirect_by_role()
        return render_template("auth/login.html")

    @app.route("/register")
    def serve_register():
        if current_user.is_authenticated:
            return _redirect_by_role()
        return render_template("auth/register.html")

    @app.route("/find-hospitals")
    def find_hospitals():
        return render_template("patient/find_hospitals.html")

    @app.route("/find-doctors")
    def find_doctors():
        return render_template("patient/find_doctors.html")

    @app.route("/specialities")
    def specialities():
        return render_template("patient/specialities.html")

    @app.route("/specialities/<slug>")
    def speciality_detail(slug):
        return render_template("patient/speciality_detail.html", slug=slug)

    @app.route("/hospital/<slug>")
    def hospital_detail(slug):
        return render_template("patient/hospital_detail.html", slug=slug)

    @app.route("/doctor/<int:doctor_id>")
    def doctor_profile(doctor_id):
        from backend.models.doctor import Doctor
        if not Doctor.query.get(doctor_id):
            return render_template("404.html"), 404
        return redirect(url_for("book_appointment", doctor_id=doctor_id))

    @app.route("/book")
    def book_appointment():
        return render_template("patient/book_appointment.html")

    @app.route("/booking/confirm/<appointment_id>")
    def booking_confirmation(appointment_id):
        return render_template("patient/booking_confirmation.html",
                               appointment_id=appointment_id)

    @app.route("/patient/dashboard")
    def patient_dashboard():
        if current_user.is_authenticated and current_user.role.value != "patient":
            return _redirect_by_role()
        return render_template("patient/dashboard.html")

    @app.route("/patient/appointments")
    def patient_appointments():
        if current_user.is_authenticated and current_user.role.value != "patient":
            return _redirect_by_role()
        return render_template("patient/appointments.html")

    @app.route("/patient/profile")
    def patient_profile():
        if current_user.is_authenticated and current_user.role.value != "patient":
            return _redirect_by_role()
        return render_template("patient/profile.html")

    @app.route("/doctor/dashboard")
    def doctor_dashboard():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value != "doctor":
            return _redirect_by_role()
        return render_template("doctor/dashboard.html")

    @app.route("/doctor/appointments")
    def doctor_appointments():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value != "doctor":
            return _redirect_by_role()
        return render_template("doctor/appointments.html")

    @app.route("/doctor/schedule")
    def doctor_schedule():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value != "doctor":
            return _redirect_by_role()
        return render_template("doctor/schedule.html")

    @app.route("/admin/dashboard")
    def admin_dashboard():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value not in ("hospital_admin", "super_admin"):
            return _redirect_by_role()
        return render_template("admin/dashboard.html")

    @app.route("/admin/appointments")
    def admin_appointments():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value not in ("hospital_admin", "super_admin"):
            return _redirect_by_role()
        return render_template("admin/appointments.html")

    @app.route("/admin/queue")
    def admin_queue():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value not in ("hospital_admin", "super_admin"):
            return _redirect_by_role()
        return render_template("admin/queue.html")

    @app.route("/superadmin/dashboard")
    def superadmin_dashboard():
        if not current_user.is_authenticated:
            return redirect("/login")
        if current_user.role.value != "super_admin":
            return _redirect_by_role()
        return render_template("superadmin/dashboard.html")

    @app.route("/about")
    def about():
        return render_template("about.html")

    # Serve uploads
    @app.route("/uploads/<path:filename>")
    def serve_upload(filename):
        from backend.models.doctor import Doctor
        from backend.models.hospital import Hospital, HospitalImage
        from backend.models.medical import MedicalRecord, Prescription
        from backend.models.patient import Patient
        from backend.models.user import UserRole

        def matches_upload(file_url):
            if not file_url:
                return False
            stored_path = unquote(urlsplit(file_url).path).lstrip("/")
            if stored_path.startswith("uploads/"):
                stored_path = stored_path[len("uploads/"):]
            requested_path = unquote(filename).replace("\\", "/").lstrip("/")
            return stored_path == requested_path

        medical_records = [
            record for record in MedicalRecord.query.filter(
                MedicalRecord.file_url.isnot(None)
            ).all() if matches_upload(record.file_url)
        ]
        prescriptions = [
            record for record in Prescription.query.filter(
                Prescription.file_url.isnot(None)
            ).all() if matches_upload(record.file_url)
        ]
        if medical_records or prescriptions:
            if not current_user.is_authenticated:
                abort(401)

            patient = Patient.query.filter_by(user_id=current_user.id).first()
            medical_files = medical_records + prescriptions
            owns_all_records = bool(patient) and all(
                record.patient_id == patient.id for record in medical_files
            )
            is_assigned_doctor = (
                not medical_records and bool(prescriptions) and all(
                    record.doctor and record.doctor.user_id == current_user.id
                    for record in prescriptions
                )
            )
            if current_user.role != UserRole.SUPER_ADMIN and not (
                    owns_all_records or is_assigned_doctor):
                abort(403)
            response = send_from_directory(
                app.config["UPLOAD_FOLDER"], filename, as_attachment=True
            )
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Cache-Control"] = "private, no-store"
            return response

        public_assets = (
            any(matches_upload(hospital.logo) for hospital in
                Hospital.query.filter(Hospital.logo.isnot(None)).all())
            or any(matches_upload(image.image_url) for image in
                   HospitalImage.query.all())
            or any(matches_upload(doctor.profile_photo) for doctor in
                   Doctor.query.filter(Doctor.profile_photo.isnot(None)).all())
        )
        if not public_assets:
            abort(404)
        response = send_from_directory(app.config["UPLOAD_FOLDER"], filename)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
        return response

    # ─── Error Handlers ───────────────────────────────────────────────────────

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("500.html"), 500

    @app.cli.command("cleanup-expired-reservations")
    def cleanup_expired_reservations_command():
        """Release expired, unconverted appointment reservations."""
        from backend.utils.slot_engine import cleanup_expired_reservations

        processed = cleanup_expired_reservations()
        print(f"Expired reservations processed: {processed}")

    return app


def _redirect_by_role():
    from flask_login import current_user
    from backend.models.user import UserRole
    redirects = {
        UserRole.PATIENT: "/patient/dashboard",
        UserRole.DOCTOR: "/doctor/dashboard",
        UserRole.HOSPITAL_ADMIN: "/admin/dashboard",
        UserRole.SUPER_ADMIN: "/superadmin/dashboard",
    }
    return redirect(redirects.get(current_user.role, "/"))


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        # Import all models to register them
        from backend.models import *
        db.create_all()
        print("✅ Database tables created.")

        # Run seed data if empty
        from backend.models.user import User
        if User.query.count() == 0:
            print("🌱 Seeding demo data...")
            from seed import seed_all
            seed_all(app)

    print("🚀 Starting MediSlot on http://localhost:5000")
    app.run(debug=True, port=5000, use_reloader=False)
