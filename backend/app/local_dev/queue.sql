-- Applied only by the marked local stack bootstrap, never by Supabase migrations.
CREATE SCHEMA IF NOT EXISTS local_queue;
REVOKE ALL ON SCHEMA local_queue FROM PUBLIC;

CREATE TABLE IF NOT EXISTS local_queue.conversion_messages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    body bytea NOT NULL CHECK (octet_length(body) BETWEEN 1 AND 1024),
    available_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    delivery_count integer NOT NULL DEFAULT 0 CHECK (delivery_count >= 0),
    claim_token uuid,
    locked_until timestamptz,
    dead_lettered_at timestamptz,
    dead_letter_reason text CHECK (length(dead_letter_reason) <= 128),
    dead_letter_description text CHECK (length(dead_letter_description) <= 512),
    completed_at timestamptz,
    CHECK ((claim_token IS NULL) = (locked_until IS NULL)),
    CHECK ((dead_lettered_at IS NULL) = (dead_letter_reason IS NULL))
);

CREATE INDEX IF NOT EXISTS conversion_messages_ready
    ON local_queue.conversion_messages (available_at, id)
    WHERE completed_at IS NULL AND dead_lettered_at IS NULL;

CREATE INDEX IF NOT EXISTS conversion_messages_dead
    ON local_queue.conversion_messages (available_at, id)
    WHERE completed_at IS NULL AND dead_lettered_at IS NOT NULL;

GRANT USAGE ON SCHEMA local_queue TO image_to_lego_dispatcher_login,
    image_to_lego_conversion_worker;
GRANT INSERT (body, available_at) ON local_queue.conversion_messages
    TO image_to_lego_dispatcher_login, image_to_lego_conversion_worker;
GRANT SELECT, UPDATE (delivery_count, claim_token, locked_until, dead_lettered_at,
    dead_letter_reason, dead_letter_description, completed_at)
    ON local_queue.conversion_messages TO image_to_lego_conversion_worker;

GRANT USAGE ON SCHEMA local_development TO image_to_lego_dispatcher_login,
    image_to_lego_conversion_worker;
GRANT SELECT ON local_development.marker TO image_to_lego_dispatcher_login,
    image_to_lego_conversion_worker;
