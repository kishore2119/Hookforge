create type endpoint_status AS ENUM(
    'active','paused','tripped','disabled'
);
create type delivery_status AS ENUM(
    'pending','in_progress','delivered','failed'
);

create table producers(
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    api_key_hash text NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now()
);

create table endpoints(
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    producer_id uuid NOT NULL REFERENCES producers(id),
    customer_ref text,
    url text NOT NULL,
    description text,
    secret_enc bytea NOT NULL,
    status endpoint_status NOT NULL DEFAULT 'active',
    max_attempts int NOT NULL DEFAULT 8,
    timeout_seconds int NOT NULL DEFAULT 10,
    consecutive_failures int NOT NULL DEFAULT 0,
    tripped_until timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);

create index on endpoints(producer_id,customer_ref);

create table subscriptions(
    endpoint_id uuid REFERENCES endpoints(id) on delete cascade,
    event_type text NOT NULL,
    PRIMARY KEY(endpoint_id,event_type)
);

create table events(
    id uuid primary key DEFAULT gen_random_uuid(),
    producer_id uuid NOT NULL REFERENCES producers(id),
    idempotency_key text NOT NULL,
    payload_hash text NOT NULL,
    type text NOT NULL,
    customer_ref text,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(producer_id,idempotency_key)
);

create index on events(producer_id,created_at,id);

create table deliveries(
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id uuid not null REFERENCES events(id),
    endpoint_id uuid not null REFERENCES endpoints(id),
    status delivery_status not null DEFAULT 'pending',
    attempts int not null default 0,
    next_attempt_at timestamptz not null default now(),
    locked_by text,
    locked_until timestamptz,
    last_status_code int,
    last_error text,
    delivered_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    UNIQUE(event_id,endpoint_id)
);

create index deliveries_due_idx on deliveries(next_attempt_at) where status = 'pending';
create index deliveries_lease_idx on deliveries(locked_until) where status = 'in_progress';

create table delivery_attempts(
    id bigserial primary key,
    delivery_id uuid not null REFERENCES deliveries(id),
    attempt_number int not null,
    started_at timestamptz not null,
    duration_ms int,
    status_code int,
    error text,
    response_snippet text,
    unique(delivery_id,attempt_number)
);