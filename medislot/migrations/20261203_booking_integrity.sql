-- Apply once to databases created before the booking integrity indexes were added.
-- These checks must return no rows before creating the unique indexes.
SELECT slot_id, COUNT(*)
FROM appointments
WHERE status != 'CANCELLED'
GROUP BY slot_id
HAVING COUNT(*) > 1;

SELECT doctor_id, hospital_id, queue_date, token_number, COUNT(*)
FROM queue_tokens
GROUP BY doctor_id, hospital_id, queue_date, token_number
HAVING COUNT(*) > 1;

CREATE UNIQUE INDEX IF NOT EXISTS uq_active_appointment_slot
ON appointments (slot_id)
WHERE status != 'CANCELLED';

CREATE UNIQUE INDEX IF NOT EXISTS uq_queue_daily_number
ON queue_tokens (doctor_id, hospital_id, queue_date, token_number);
