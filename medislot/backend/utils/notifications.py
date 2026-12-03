"""Notification utilities (email simulation in dev mode)."""
from ..models.database import db
from ..models.notification import Notification
import logging

logger = logging.getLogger(__name__)


def create_notification(user_id: int, title: str, message: str,
                        notification_type: str, reference_id: int = None,
                        reference_type: str = None):
    """Create an in-app notification."""
    n = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        reference_id=reference_id,
        reference_type=reference_type
    )
    db.session.add(n)
    db.session.commit()
    logger.info(f"Notification created for user {user_id}: {title}")
    return n


def notify_booking_confirmation(appointment):
    """Send booking confirmation notification."""
    slot = appointment.slot
    title = "Appointment Confirmed!"
    message = (
        f"Your appointment with Dr. {appointment.doctor.user.first_name} "
        f"{appointment.doctor.user.last_name} at {appointment.hospital.name} "
        f"on {slot.slot_date.strftime('%d %b %Y')} at {_format_time(slot.start_time)} "
        f"has been confirmed. Booking ID: {appointment.appointment_id}"
    )
    create_notification(
        user_id=appointment.patient.user_id,
        title=title,
        message=message,
        notification_type="booking_confirmation",
        reference_id=appointment.id,
        reference_type="appointment"
    )
    # In production: send email and SMS here


def notify_appointment_cancellation(appointment, cancelled_by: str):
    """Send cancellation notification."""
    slot = appointment.slot
    message = (
        f"Your appointment (ID: {appointment.appointment_id}) with "
        f"Dr. {appointment.doctor.user.first_name} {appointment.doctor.user.last_name} "
        f"on {slot.slot_date.strftime('%d %b %Y')} at {_format_time(slot.start_time)} "
        f"has been cancelled. Reason: {appointment.cancellation_reason or 'Not specified'}"
    )
    create_notification(
        user_id=appointment.patient.user_id,
        title="Appointment Cancelled",
        message=message,
        notification_type="cancellation",
        reference_id=appointment.id,
        reference_type="appointment"
    )


def notify_appointment_reminder(appointment):
    """Send 24-hour reminder."""
    slot = appointment.slot
    message = (
        f"Reminder: You have an appointment with Dr. "
        f"{appointment.doctor.user.first_name} {appointment.doctor.user.last_name} "
        f"tomorrow at {_format_time(slot.start_time)} at {appointment.hospital.name}. "
        f"Token: #{appointment.queue_token.token_number if appointment.queue_token else 'N/A'}"
    )
    create_notification(
        user_id=appointment.patient.user_id,
        title="Appointment Reminder",
        message=message,
        notification_type="reminder",
        reference_id=appointment.id,
        reference_type="appointment"
    )


def _format_time(time_str: str) -> str:
    """Convert 24h time to 12h format."""
    try:
        h, m = map(int, time_str.split(":"))
        period = "AM" if h < 12 else "PM"
        h12 = h % 12 or 12
        return f"{h12:02d}:{m:02d} {period}"
    except Exception:
        return time_str
