-- Idempotent: safe to run on every start. Later changes become numbered migrations.

create table if not exists users (
    id            text primary key,
    name          text not null,
    role          text not null check (role in ('technician', 'supervisor', 'head')),
    is_expert     boolean not null default false,
    leaving_date  date
);

create table if not exists machines (
    id        text primary key,            -- the id printed in the QR code, e.g. CNC-03
    name      text not null,
    model     text not null default '',
    location  text not null default '',
    context   text not null default ''     -- known alarms/notes, fed to the AI as context
);

-- Columns for what we filter and join on; the card itself is one JSONB document.
create table if not exists cards (
    id           uuid primary key default gen_random_uuid(),
    machine_id   text not null references machines (id),
    type         text not null check (type in ('fix', 'setup', 'tuning')),
    status       text not null default 'draft' check (status in ('draft', 'verified')),
    expert_id    text not null references users (id),
    verified_by  text references users (id),
    verified_at  timestamptz,
    language     text not null,
    body         jsonb not null,
    created_at   timestamptz not null default now(),
    -- a verified card must say who verified it and when
    check (status = 'draft' or (verified_by is not null and verified_at is not null))
);
create index if not exists cards_machine_idx on cards (machine_id, type, status);

create table if not exists feedback (
    id          bigserial primary key,
    card_id     uuid not null references cards (id) on delete cascade,
    user_id     text not null references users (id),
    worked      boolean not null,
    is_sample   boolean not null default false,   -- seeded demo data is always labelled
    created_at  timestamptz not null default now()
);
create index if not exists feedback_card_idx on feedback (card_id);

-- One interview = one session. State lives in the database (not in server memory), because
-- Lambda may handle each request on a different machine.
create table if not exists sessions (
    id               uuid primary key default gen_random_uuid(),
    machine_id       text not null references machines (id),
    card_type        text not null check (card_type in ('fix', 'setup', 'tuning')),
    expert_id        text not null references users (id),
    language         text not null default 'hi-IN',
    turns            jsonb not null default '[]',       -- [{who: expert|ai, text, audio_key}]
    status           text not null default 'awaiting_answer'
                     check (status in ('awaiting_answer', 'processing', 'done', 'failed')),
    pending_job      text,                               -- Transcribe job we are waiting for
    pending_audio_key text,                              -- the S3 file that job is transcribing
    complete         boolean not null default false,     -- AI says it has enough for a card
    error            text,
    card_id          uuid references cards (id),
    created_at       timestamptz not null default now()
);
alter table sessions add column if not exists missing jsonb not null default '[]';
alter table sessions add column if not exists photos jsonb not null default '[]';
alter table sessions add column if not exists summary jsonb not null default '{}';
-- where a card came from: the expert's voice clips (with their text) and photos of the machine
alter table cards add column if not exists sources jsonb not null default '[]';
alter table cards add column if not exists photos jsonb not null default '[]';
