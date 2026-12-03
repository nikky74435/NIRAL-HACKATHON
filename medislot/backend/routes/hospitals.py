"""Hospital discovery and detail routes."""
from flask import Blueprint, request, jsonify
from sqlalchemy import or_, and_

from ..models.database import db
from ..models.hospital import Hospital
from ..models.department import Department
from ..models.doctor import Doctor, DoctorHospitalAssignment
from ..models.review import Review

hospitals_bp = Blueprint("hospitals", __name__, url_prefix="/api/hospitals")


@hospitals_bp.route("/", methods=["GET"])
def list_hospitals():
    """Search and filter hospitals."""
    query_text = request.args.get("q", "").strip()
    city = request.args.get("city", "").strip()
    pincode = request.args.get("pincode", "").strip()
    speciality = request.args.get("speciality", "").strip()
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 10))
    sort_by = request.args.get("sort_by", "rating")  # rating, name, newest

    q = Hospital.query.filter_by(is_active=True)

    if query_text:
        q = q.filter(or_(
            Hospital.name.ilike(f"%{query_text}%"),
            Hospital.description.ilike(f"%{query_text}%"),
            Hospital.address_line1.ilike(f"%{query_text}%")
        ))

    if city:
        q = q.filter(Hospital.city.ilike(f"%{city}%"))

    if pincode:
        q = q.filter(Hospital.pincode == pincode)

    if speciality:
        # Filter hospitals that have this speciality department
        hospital_ids = db.session.query(Department.hospital_id).filter(
            Department.slug == speciality,
            Department.is_active == True
        ).subquery()
        q = q.filter(Hospital.id.in_(hospital_ids))

    if sort_by == "rating":
        q = q.order_by(Hospital.overall_rating.desc())
    elif sort_by == "name":
        q = q.order_by(Hospital.name.asc())
    else:
        q = q.order_by(Hospital.created_at.desc())

    total = q.count()
    hospitals = q.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "hospitals": [h.to_dict() for h in hospitals],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    })


@hospitals_bp.route("/<slug>", methods=["GET"])
def get_hospital(slug):
    """Get detailed hospital information."""
    hospital = Hospital.query.filter_by(slug=slug, is_active=True).first()
    if not hospital:
        return jsonify({"error": "Hospital not found"}), 404

    # Get departments with doctor count
    departments = Department.query.filter_by(
        hospital_id=hospital.id, is_active=True
    ).order_by(Department.display_order).all()

    dept_list = []
    for dept in departments:
        doctor_count = DoctorHospitalAssignment.query.filter_by(
            hospital_id=hospital.id,
            department_id=dept.id,
            is_active=True
        ).count()
        d = dept.to_dict()
        d["doctor_count"] = doctor_count
        dept_list.append(d)

    # Get featured doctors
    assignments = DoctorHospitalAssignment.query.filter_by(
        hospital_id=hospital.id, is_active=True
    ).limit(8).all()

    doctors = []
    for a in assignments:
        doc = Doctor.query.get(a.doctor_id)
        if doc and doc.is_active:
            doctors.append(doc.to_dict())

    # Get reviews
    reviews = Review.query.filter_by(
        hospital_id=hospital.id, is_approved=True
    ).order_by(Review.created_at.desc()).limit(5).all()

    # Get images
    images = [img.image_url for img in hospital.images.order_by(
        hospital.images.property.mapper.class_.is_primary.desc()
    ).all()]

    data = hospital.to_dict()
    data["departments"] = dept_list
    data["featured_doctors"] = doctors
    data["reviews"] = [r.to_dict() for r in reviews]
    data["images"] = images

    return jsonify(data)


@hospitals_bp.route("/<slug>/departments", methods=["GET"])
def get_hospital_departments(slug):
    hospital = Hospital.query.filter_by(slug=slug, is_active=True).first()
    if not hospital:
        return jsonify({"error": "Hospital not found"}), 404

    departments = Department.query.filter_by(
        hospital_id=hospital.id, is_active=True
    ).order_by(Department.display_order).all()

    return jsonify({"departments": [d.to_dict() for d in departments]})


@hospitals_bp.route("/<slug>/doctors", methods=["GET"])
def get_hospital_doctors(slug):
    hospital = Hospital.query.filter_by(slug=slug, is_active=True).first()
    if not hospital:
        return jsonify({"error": "Hospital not found"}), 404

    department_id = request.args.get("department_id", type=int)

    q = DoctorHospitalAssignment.query.filter_by(
        hospital_id=hospital.id, is_active=True
    )
    if department_id:
        q = q.filter_by(department_id=department_id)

    assignments = q.all()
    doctors = []
    for a in assignments:
        doc = Doctor.query.get(a.doctor_id)
        if doc and doc.is_active:
            d = doc.to_dict()
            d["consultation_fee"] = a.consultation_fee_override or doc.consultation_fee
            doctors.append(d)

    return jsonify({"doctors": doctors})


@hospitals_bp.route("/cities", methods=["GET"])
def get_cities():
    """Return distinct cities with hospital counts."""
    from sqlalchemy import func
    results = db.session.query(
        Hospital.city,
        func.count(Hospital.id).label("count")
    ).filter_by(is_active=True).group_by(Hospital.city).order_by(
        func.count(Hospital.id).desc()
    ).all()

    return jsonify({
        "cities": [{"city": r.city, "count": r.count} for r in results]
    })
