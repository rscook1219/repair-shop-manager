-- Repair Shop Manager database schema (PostgreSQL)

CREATE TABLE customers (
    id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    address TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE devices (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(id),
    type TEXT NOT NULL,
    brand TEXT,
    model TEXT,
    serial_number TEXT,
    notes TEXT
);
CREATE TABLE tickets (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id INTEGER NOT NULL REFERENCES devices(id),
    problem TEXT NOT NULL,
    diagnosis TEXT,
    status TEXT NOT NULL DEFAULT 'new'
           CHECK (status IN ('new', 'diagnosing', 'awaiting_approval', 'in_repair', 'completed', 'cancelled')),
           repair_approved BOOLEAN NOT NULL DEFAULT FALSE,
           created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
           completed_at TIMESTAMPTZ,
);
