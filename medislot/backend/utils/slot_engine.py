"""
Core slot generation and reservation engine.
Handles concurrency-safe slot reservation using database-level locking.
"""
import sqlite3
import time
from datetime import datetime, date, timedelta
from sqlalchemy import exists, func, or_, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from flask import current_app

from ..models.database import db
from ..models.appointment import (
    Appointment,
    AppointmentSlot,
    AppointmentStatus,
    SlotReservation,
    SlotStatus,
)
from ..models.schedule import DoctorSchedule, DoctorBreak, DoctorLeave


SLOT_RESERVATION_TIMEOUT_MINUTES = 10
RESERVATION_CLEANUP_BATCH_SIZE = 100
SQLITE_LOCK_RETRIES = 5


def _time_to_minutes(t: str) -> int:
    """Convert 'HH:MM' to minutes since midnight."""
    h, m = map(int, t.split(":"))
    return h * 60 + m


def _minutes_to_time(m: int) -> str:
    """Convert minutes since midnight to 'HH:MM'."""
    return f"{m // 60:02d}:{m % 60:02d}"


def generate_slots_for_date(doctor_id: int, hospital_id: int, slot_date: date) -> list:
    """
    Generate (and persist) appointment slots for a doctor on a given date.
    Returns list of AppointmentSlot objects.
    Idempotent: safe to call multiple times.
    """
    day_of_week = slot_date.weekday()  # 0=Monday

    # Find applicable schedules
    schedules = DoctorSchedule.query.filter_by(
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        day_of_week=day_of_week,
        is_active=True
    ).all()

    if not schedules:
        return []

    # Check if doctor is on leave
    leave = DoctorLeave.query.filter(
        DoctorLeave.doctor_id == doctor_id,
        ((DoctorLeave.hospital_id == hospital_id) |
         (DoctorLeave.hospital_id.is_(None))),
        DoctorLeave.start_date <= slot_date,
        DoctorLeave.end_date >= slot_date,
        DoctorLeave.is_approved.is_(True)
    ).first()

    if leave:
        return []

    # Collect break periods for this day
    breaks = DoctorBreak.query.filter(
        DoctorBreak.doctor_id == doctor_id,
        DoctorBreak.hospital_id == hospital_id,
        DoctorBreak.is_active == True,
        (DoctorBreak.day_of_week == day_of_week) | (DoctorBreak.day_of_week == None)
    ).all()

    break_ranges = [(_time_to_minutes(b.start_time), _time_to_minutes(b.end_time))
                    for b in breaks]

    new_slots = []
    new_slot_starts = set()

    for schedule in schedules:
        start_min = _time_to_minutes(schedule.start_time)
        end_min = _time_to_minutes(schedule.end_time)
        duration = schedule.slot_duration_minutes
        if duration is None or duration <= 0 or start_min >= end_min:
            continue

        current = start_min
        while current + duration <= end_min:
            slot_start = _minutes_to_time(current)
            slot_end = _minutes_to_time(current + duration)

            # Skip if slot overlaps with a break
            in_break = any(current < be and bs < current + duration
                           for bs, be in break_ranges)
            if in_break:
                current += duration
                continue

            # Check if slot already exists
            existing = AppointmentSlot.query.filter_by(
                doctor_id=doctor_id,
                hospital_id=hospital_id,
                slot_date=slot_date,
                start_time=slot_start
            ).first()

            if not existing:
                slot = AppointmentSlot(
                    doctor_id=doctor_id,
                    hospital_id=hospital_id,
                    slot_date=slot_date,
                    start_time=slot_start,
                    end_time=slot_end,
                    status=SlotStatus.AVAILABLE
                )
                db.session.add(slot)
                new_slots.append(slot)
                new_slot_starts.add(slot_start)

            current += duration

    if new_slots:
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            persisted_starts = set(
                db.session.query(AppointmentSlot.start_time).filter_by(
                    doctor_id=doctor_id,
                    hospital_id=hospital_id,
                    slot_date=slot_date
                ).all()
            )
            persisted_starts = {row[0] for row in persisted_starts}
            if not new_slot_starts.issubset(persisted_starts):
                raise

    # Return all slots for this date
    return AppointmentSlot.query.filter_by(
        doctor_id=doctor_id,
        hospital_id=hospital_id,
        slot_date=slot_date
    ).order_by(AppointmentSlot.start_time).all()


def get_available_slots(doctor_id: int, hospital_id: int, slot_date: date) -> list:
    """Return available (not booked/reserved) slots for a doctor on a date."""
    # First generate slots if not done yet
    slots = generate_slots_for_date(doctor_id, hospital_id, slot_date)

    # Expire stale holds before returning availability.
    _release_expired_reservations()

    available = []
    changed = False
    now = datetime.now()
    for slot in slots:
        if (slot.slot_date < now.date() or
                (slot.slot_date == now.date() and
                 _time_to_minutes(slot.start_time) <= now.hour * 60 + now.minute)):
            continue
        if slot.status == SlotStatus.AVAILABLE:
            if slot.reservation and slot.reservation.is_converted:
                db.session.delete(slot.reservation)
                changed = True
            available.append(slot)
        elif slot.status == SlotStatus.RESERVED:
            if not slot.reservation:
                slot.status = SlotStatus.AVAILABLE
                changed = True
                available.append(slot)
            else:
                exp = slot.reservation.expires_at
                if hasattr(exp, 'tzinfo') and exp.tzinfo is not None:
                    exp = exp.replace(tzinfo=None)
                if exp <= datetime.utcnow():
                    slot.status = SlotStatus.AVAILABLE
                    db.session.delete(slot.reservation)
                    changed = True
                    available.append(slot)

    if changed:
        db.session.commit()
    return available


def reserve_slot(slot_id: int, user_id: int) -> dict:
    """
    Atomically reserve a slot for a user during checkout.
    Returns {'success': True, 'token': ..., 'expires_at': ...} or {'success': False, 'error': ...}
    Uses row-level locking to prevent race conditions.
    """
    import uuid
    from datetime import timedelta

    try:
        now = _now_naive()
        slot = AppointmentSlot.query.with_for_update().filter_by(id=slot_id).first()
        if not slot:
            return {"success": False, "error": "Slot not found."}
        local_now = datetime.now()
        if (slot.slot_date < local_now.date() or
                (slot.slot_date == local_now.date() and
                 _time_to_minutes(slot.start_time) <=
                 local_now.hour * 60 + local_now.minute)):
            return {"success": False, "error": "Cannot reserve a past time slot."}

        reservation = SlotReservation.query.with_for_update().filter_by(
            slot_id=slot_id
        ).first()
        if reservation and reservation.is_converted:
            if slot.status != SlotStatus.AVAILABLE:
                return {"success": False, "error": "Slot is not available."}
            # A converted reservation belongs to a cancelled historical booking.
            db.session.delete(reservation)
            db.session.flush()
        elif reservation:
            expiry = reservation.expires_at
            if expiry.tzinfo is not None:
                expiry = expiry.replace(tzinfo=None)
            if expiry > now:
                if (reservation.user_id == user_id and
                        slot.status == SlotStatus.RESERVED):
                    return {
                        "success": True,
                        "token": reservation.reservation_token,
                        "expires_at": reservation.expires_at.isoformat(),
                        "reused": True
                    }
                return {"success": False, "error": "Slot is not available."}

            if slot.status == SlotStatus.RESERVED:
                slot.status = SlotStatus.AVAILABLE
            db.session.delete(reservation)
            db.session.flush()

        if slot.status != SlotStatus.AVAILABLE:
            return {"success": False, "error": "Slot is not available."}

        # Release any existing reservation by this user for a different slot
        old_res = SlotReservation.query.with_for_update().filter_by(
            user_id=user_id, is_converted=False
        ).all()
        for r in old_res:
            if r.slot_id != slot_id:
                old_slot = AppointmentSlot.query.with_for_update().get(r.slot_id)
                if old_slot and old_slot.status == SlotStatus.RESERVED:
                    old_slot.status = SlotStatus.AVAILABLE
                db.session.delete(r)

        expires_at = now + timedelta(
            minutes=SLOT_RESERVATION_TIMEOUT_MINUTES)

        reservation = SlotReservation(
            slot_id=slot_id,
            user_id=user_id,
            reservation_token=str(uuid.uuid4()),
            reserved_at=now,
            expires_at=expires_at
        )

        slot.status = SlotStatus.RESERVED
        db.session.add(reservation)
        db.session.commit()

        return {
            "success": True,
            "token": reservation.reservation_token,
            "expires_at": expires_at.isoformat()
        }

    except IntegrityError:
        db.session.rollback()
        return {"success": False, "error": "Slot was just taken. Please select another."}
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}


def _now_naive():
    """Return current UTC time as naive datetime for SQLite compatibility."""
    return datetime.utcnow()


def confirm_slot(slot_id: int, reservation_token: str,
                 user_id: int | None = None) -> dict:
    """
    Confirm that the reserved slot token is still valid before finalizing booking.
    """
    slot = AppointmentSlot.query.with_for_update().filter_by(id=slot_id).first()
    if not slot:
        return {"valid": False, "error": "Slot not found."}

    reservation_query = SlotReservation.query.with_for_update().filter_by(
        slot_id=slot_id,
        reservation_token=reservation_token,
        is_converted=False
    )
    if user_id is not None:
        reservation_query = reservation_query.filter_by(user_id=user_id)
    reservation = reservation_query.first()

    if not reservation:
        return {"valid": False, "error": "Reservation not found."}

    # Always use naive UTC (SQLite strips tzinfo on storage)
    now_utc = datetime.utcnow()
    exp = reservation.expires_at
    # Strip any tzinfo that may have been stored from an earlier timezone-aware value
    if exp is not None and hasattr(exp, 'tzinfo') and exp.tzinfo is not None:
        exp = exp.replace(tzinfo=None)

    if exp <= now_utc:
        # Release the slot
        if slot.status == SlotStatus.RESERVED:
            slot.status = SlotStatus.AVAILABLE
        db.session.delete(reservation)
        return {"valid": False, "error": "Reservation has expired. Please rebook."}

    local_now = datetime.now()
    if (slot.slot_date < local_now.date() or
            (slot.slot_date == local_now.date() and
             _time_to_minutes(slot.start_time) <=
             local_now.hour * 60 + local_now.minute)):
        if slot.status == SlotStatus.RESERVED:
            slot.status = SlotStatus.AVAILABLE
        db.session.delete(reservation)
        return {"valid": False, "error": "Appointment time has passed."}

    if slot.status != SlotStatus.RESERVED:
        return {"valid": False, "error": "Slot is no longer reserved."}

    return {"valid": True, "reservation": reservation}


def finalize_booking(slot_id: int, reservation_token: str,
                     user_id: int | None = None) -> dict:
    """
    Mark slot as BOOKED and reservation as converted.
    Call this after appointment record is created.
    """
    result = confirm_slot(slot_id, reservation_token, user_id)
    if not result["valid"]:
        return result

    reservation = result["reservation"]
    slot = AppointmentSlot.query.with_for_update().filter_by(id=slot_id).first()
    if not slot:
        return {"success": False, "error": "Slot not found."}

    slot.status = SlotStatus.BOOKED
    reservation.is_converted = True
    return {"success": True}


def cleanup_expired_reservations(
        batch_size: int = RESERVATION_CLEANUP_BATCH_SIZE) -> int:
    """Release expired, unconverted reservations in bounded transactions."""
    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero")

    total_processed = 0
    while True:
        processed, selected = _cleanup_expired_reservation_batch(batch_size)
        total_processed += processed
        if selected < batch_size or processed == 0:
            break

    current_app.logger.info(
        "Expired reservation cleanup completed: processed=%d",
        total_processed,
    )
    return total_processed


def _cleanup_expired_reservation_batch(batch_size: int) -> tuple[int, int]:
    dialect = db.engine.dialect.name
    for attempt in range(SQLITE_LOCK_RETRIES):
        session = Session(db.engine)
        try:
            if dialect == "sqlite":
                # Acquire SQLite's write lock before reading candidates so a
                # booking transaction cannot race the cleanup decision.
                session.execute(text("BEGIN IMMEDIATE"))

            now = datetime.utcnow()
            has_active_appointment = exists(
                select(Appointment.id).where(
                    Appointment.slot_id == SlotReservation.slot_id,
                    or_(
                        Appointment.status.is_(None),
                        Appointment.status != AppointmentStatus.CANCELLED,
                    ),
                )
            )
            expired_query = (
                select(SlotReservation)
                .where(
                    SlotReservation.expires_at <= now,
                    SlotReservation.is_converted.is_(False),
                    ~has_active_appointment,
                )
                .order_by(SlotReservation.expires_at, SlotReservation.id)
                .limit(batch_size)
                .with_for_update()
            )
            reservations = session.scalars(expired_query).all()

            protected_count = session.scalar(
                select(func.count())
                .select_from(SlotReservation)
                .where(
                    SlotReservation.expires_at <= now,
                    SlotReservation.is_converted.is_(False),
                    has_active_appointment,
                )
            )
            if protected_count:
                current_app.logger.warning(
                    "Leaving %d expired reservation(s) linked to active "
                    "appointments untouched",
                    protected_count,
                )

            if not reservations:
                session.rollback()
                return 0, 0

            processed = 0
            for reservation in reservations:
                slot = session.scalar(
                    select(AppointmentSlot)
                    .where(AppointmentSlot.id == reservation.slot_id)
                    .with_for_update()
                )
                active_appointment = session.scalar(
                    select(Appointment.id)
                    .where(
                        Appointment.slot_id == reservation.slot_id,
                        or_(
                            Appointment.status.is_(None),
                            Appointment.status != AppointmentStatus.CANCELLED,
                        ),
                    )
                    .limit(1)
                )
                if active_appointment:
                    current_app.logger.warning(
                        "Leaving expired reservation %d untouched because "
                        "slot %d has an active appointment",
                        reservation.id,
                        reservation.slot_id,
                    )
                    continue

                if slot and slot.status == SlotStatus.RESERVED:
                    slot.status = SlotStatus.AVAILABLE
                session.delete(reservation)
                processed += 1

            session.commit()
            return processed, len(reservations)
        except OperationalError as error:
            session.rollback()
            if (dialect != "sqlite" or not _is_sqlite_lock_error(error) or
                    attempt == SQLITE_LOCK_RETRIES - 1):
                current_app.logger.exception(
                    "Expired reservation cleanup batch failed"
                )
                raise

            delay = 0.1 * (2 ** attempt)
            current_app.logger.warning(
                "SQLite is busy during reservation cleanup; retrying in %.1f "
                "seconds (attempt %d/%d)",
                delay,
                attempt + 1,
                SQLITE_LOCK_RETRIES,
            )
            time.sleep(delay)
        except Exception:
            session.rollback()
            current_app.logger.exception(
                "Expired reservation cleanup batch failed"
            )
            raise
        finally:
            session.close()

    return 0, 0


def _is_sqlite_lock_error(error: OperationalError) -> bool:
    original = error.orig
    error_code = getattr(original, "sqlite_errorcode", None)
    if error_code is not None:
        base_code = error_code & 0xFF
        if base_code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return True
    message = str(original).lower()
    return "database is locked" in message or "database table is locked" in message


def _release_expired_reservations():
    """Keep availability-triggered cleanup working for existing callers."""
    cleanup_expired_reservations()


def get_doctor_availability(doctor_id: int, hospital_id: int,
                            start_date: date, days: int = 30) -> dict:
    """
    Returns a dict of {date_str: slot_count} for calendar display.
    """
    result = {}
    today = date.today()

    for i in range(days):
        d = start_date + timedelta(days=i)
        if d < today:
            result[d.isoformat()] = {"available": 0, "total": 0}
            continue

        slots = get_available_slots(doctor_id, hospital_id, d)
        all_slots = AppointmentSlot.query.filter_by(
            doctor_id=doctor_id,
            hospital_id=hospital_id,
            slot_date=d
        ).count()

        result[d.isoformat()] = {
            "available": len(slots),
            "total": all_slots
        }

    return result
