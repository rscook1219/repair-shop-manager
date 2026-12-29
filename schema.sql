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
           completed_at TIMESTAMPTZ
);
CREATE TABLE services (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    is_bundle BOOLEAN NOT NULL DEFAULt FALSE,
    active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE ticket_items (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id INTEGER NOT NULL REFERENCES tickets(id),
    service_id INTEGER REFERENCES services(id),
    description TEXT,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    CHECK (service_id IS NOT NULL OR description IS NOT NULL)
);
CREATE TABLE invoices (
id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
ticket_id INTEGER NOT NULL UNIQUE REFERENCES tickets(id),
invoice_number TEXT NOT NULL UNIQUE,
total NUMERIC(10,2) NOT NULL CHECK (total >= 0),
issued_at TIMESTAMPTZ NOT NULL DEFAULT now(),
paid_at TIMESTAMPTZ
);