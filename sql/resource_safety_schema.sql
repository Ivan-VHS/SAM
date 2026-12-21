-- Persistent fail-closed capability gate for host operations.
-- This is a database admission boundary; kernel/device operations still require DAK grants.
CREATE TABLE IF NOT EXISTS sam_capability_grants (
    grant_id uuid PRIMARY KEY,
    principal_id text NOT NULL,
    resource_id text NOT NULL,
    object_id text NOT NULL,
    object_generation bigint NOT NULL CHECK (object_generation > 0),
    operation text NOT NULL,
    range_start bigint NOT NULL CHECK (range_start >= 0),
    range_end bigint NOT NULL CHECK (range_end > range_start),
    expires_at timestamptz NOT NULL,
    operation_quota bigint NOT NULL CHECK (operation_quota > 0),
    byte_quota bigint NOT NULL CHECK (byte_quota >= 0),
    operation_count bigint NOT NULL DEFAULT 0 CHECK (operation_count >= 0),
    bytes_used bigint NOT NULL DEFAULT 0 CHECK (bytes_used >= 0),
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (operation_count <= operation_quota),
    CHECK (bytes_used <= byte_quota)
);

CREATE TABLE IF NOT EXISTS sam_capability_sequences (
    principal_id text NOT NULL,
    resource_id text NOT NULL,
    object_id text NOT NULL,
    operation text NOT NULL,
    last_sequence bigint NOT NULL CHECK (last_sequence >= 0),
    PRIMARY KEY (principal_id, resource_id, object_id, operation)
);

CREATE TABLE IF NOT EXISTS sam_effect_reservations (
    reservation_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    grant_id uuid NOT NULL REFERENCES sam_capability_grants(grant_id),
    principal_id text NOT NULL,
    resource_id text NOT NULL,
    object_id text NOT NULL,
    object_generation bigint NOT NULL,
    operation text NOT NULL,
    range_start bigint NOT NULL,
    range_end bigint NOT NULL,
    sequence_number bigint NOT NULL,
    requested_bytes bigint NOT NULL,
    admitted_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE OR REPLACE FUNCTION sam_reserve_effect(
    p_grant_id uuid,
    p_principal_id text,
    p_resource_id text,
    p_object_id text,
    p_object_generation bigint,
    p_operation text,
    p_range_start bigint,
    p_range_end bigint,
    p_sequence bigint,
    p_requested_bytes bigint,
    p_now timestamptz DEFAULT clock_timestamp()
) RETURNS bigint
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
DECLARE
    g sam_capability_grants%ROWTYPE;
    admitted_sequence bigint;
    reservation bigint;
BEGIN
    IF p_principal_id IS NULL OR p_principal_id = '' OR
       p_resource_id IS NULL OR p_resource_id = '' OR
       p_object_id IS NULL OR p_object_id = '' OR
       p_operation IS NULL OR p_operation = '' OR
       p_object_generation <= 0 OR p_range_start < 0 OR
       p_range_end <= p_range_start OR p_sequence <= 0 OR
       p_requested_bytes < 0 OR p_requested_bytes > (p_range_end - p_range_start) THEN
        RAISE EXCEPTION 'invalid effect request' USING ERRCODE = '22023';
    END IF;

    SELECT * INTO g
      FROM public.sam_capability_grants
     WHERE grant_id = p_grant_id
     FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'missing host capability' USING ERRCODE = '42501';
    END IF;
    IF g.revoked_at IS NOT NULL OR g.expires_at <= p_now THEN
        RAISE EXCEPTION 'expired or revoked host capability' USING ERRCODE = '42501';
    END IF;
    IF g.principal_id <> p_principal_id OR g.resource_id <> p_resource_id OR
       g.object_id <> p_object_id OR g.object_generation <> p_object_generation THEN
        RAISE EXCEPTION 'capability principal/resource/object generation mismatch' USING ERRCODE = '42501';
    END IF;
    IF g.operation <> p_operation THEN
        RAISE EXCEPTION 'capability operation mismatch' USING ERRCODE = '42501';
    END IF;
    IF p_range_start < g.range_start OR p_range_end > g.range_end THEN
        RAISE EXCEPTION 'requested range exceeds capability scope' USING ERRCODE = '42501';
    END IF;
    IF g.operation_count >= g.operation_quota OR
       p_requested_bytes > (g.byte_quota - g.bytes_used) THEN
        RAISE EXCEPTION 'capability quota exhausted' USING ERRCODE = '42501';
    END IF;

    INSERT INTO public.sam_capability_sequences(
        principal_id, resource_id, object_id, operation, last_sequence
    ) VALUES (
        p_principal_id, p_resource_id, p_object_id, p_operation, p_sequence
    )
    ON CONFLICT (principal_id, resource_id, object_id, operation)
    DO UPDATE SET last_sequence = EXCLUDED.last_sequence
      WHERE public.sam_capability_sequences.last_sequence < EXCLUDED.last_sequence
    RETURNING last_sequence INTO admitted_sequence;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'replayed or out-of-order operation sequence' USING ERRCODE = '42501';
    END IF;

    UPDATE public.sam_capability_grants
       SET operation_count = operation_count + 1,
           bytes_used = bytes_used + p_requested_bytes
     WHERE grant_id = p_grant_id;

    INSERT INTO public.sam_effect_reservations(
        grant_id, principal_id, resource_id, object_id, object_generation,
        operation, range_start, range_end, sequence_number, requested_bytes
    ) VALUES (
        p_grant_id, p_principal_id, p_resource_id, p_object_id, p_object_generation,
        p_operation, p_range_start, p_range_end, p_sequence, p_requested_bytes
    ) RETURNING reservation_id INTO reservation;

    RETURN reservation;
END;
$$;

REVOKE ALL ON FUNCTION sam_reserve_effect(
    uuid, text, text, text, bigint, text, bigint, bigint, bigint, bigint, timestamptz
) FROM PUBLIC;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON
    sam_capability_grants, sam_capability_sequences, sam_effect_reservations FROM PUBLIC;
