import os
from datetime import datetime
from decimal import Decimal

import psycopg
from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel, Field
from typing import Literal

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:devpassword@localhost:5432/repair_shop",
)

app = FastAPI(title="Repair Shop Manager")

class Service(BaseModel):
    id: int
    name: str
    price: Decimal
    is_bundle: bool

@app.get("/services")
def list_services() -> list[Service]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        return conn.execute(
            "SELECT id, name, price, is_bundle FROM services WHERE active ORDER BY id"
        ).fetchall()
    
class CustomerCreate(BaseModel):
    name: str = Field(min_length=1)
    phone: str = Field(min_length=1)
    email: str | None = None
    address: str | None = None

class Customer(CustomerCreate):
    id: int
    created_at: datetime

@app.post("/customers", status_code=201)
def create_customer(customer: CustomerCreate) -> Customer:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        return conn.execute(
            """
            INSERT INTO customers (name, phone, email, address)
            VALUES (%(name)s, %(phone)s, %(email)s, %(address)s)
            RETURNING id, name, phone, email, address, created_at
            """,
            customer.model_dump(),
        ).fetchone()

@app.get("/customers")
def list_customers() -> list[Customer]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        return conn.execute(
            """
            SELECT id, name, phone, email, address, created_at
            FROM customers
            ORDER BY name
            """
        ).fetchall()
    
class DeviceCreate(BaseModel):
    customer_id: int
    type: str = Field(min_length=1)
    brand: str | None = None
    model: str | None = None
    serial_number: str | None = None
    notes: str | None = None

class Device(DeviceCreate):
    id: int

@app.post("/devices", status_code=201)
def create_device(device: DeviceCreate) -> Device:
    try:
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
            return conn.execute(
                """
                INSERT INTO devices
                    (customer_id, type, brand, model, serial_number, notes)
                VALUES
                     (%(customer_id)s, %(type)s, %(brand)s, %(model)s, %(serial_number)s, %(notes)s)
                RETURNING id, customer_id, type, brand, model, serial_number, notes
                """,
                device.model_dump(),
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="Customer not found")

@app.get("/devices")
def list_devices() -> list[Device]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        return conn.execute(
            """
            SELECT id, customer_id, type, brand, model, serial_number, notes
            FROM devices
            ORDER BY id
            """
        ).fetchall()

class TicketCreate(BaseModel):
    device_id: int
    problem: str = Field(min_length=1)

class Ticket(TicketCreate):
    id: int
    diagnosis: str | None
    status: str
    repair_approved: bool
    created_at: datetime
    completed_at: datetime | None

@app.post("/tickets", status_code=201)
def create_ticket(ticket: TicketCreate) -> Ticket:
    try:
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
            return conn.execute(
                """
                INSERT INTO tickets (device_id, problem)
                VALUES (%(device_id)s, %(problem)s)
                RETURNING id, device_id, problem, diagnosis, status, repair_approved, created_at, completed_at
                """,
                ticket.model_dump(), 
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="Device not found")

@app.get("/tickets")
def list_tickets() -> list[Ticket]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        return conn.execute(
            """
            SELECT id, device_id, problem, diagnosis, status, repair_approved, created_at, completed_at
            FROM tickets
            ORDER BY id
            """
        ).fetchall()

class TicketUpdate(BaseModel):
    diagnosis: str | None = None
    status: Literal[
        "new", "diagnosing", "awaiting_approval", "in_repair", "completed", "cancelled",
    ] | None = None

class TicketUpdate(BaseModel):
    diagnosis: str | None = None
    status: Literal[
        "new", "diagnosing", "awaiting_approval",
        "in_repair", "completed", "cancelled",
    ] | None = None
    repair_approved: bool | None = None


@app.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: int, changes: TicketUpdate) -> Ticket:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        ticket = conn.execute(
            """
            UPDATE tickets
            SET diagnosis = COALESCE(%(diagnosis)s, diagnosis),
                status = COALESCE(%(status)s, status),
                repair_approved = COALESCE(%(repair_approved)s, repair_approved),
                completed_at = CASE
                    WHEN %(status)s = 'completed' THEN COALESCE(completed_at, now())
                    WHEN %(status)s IS NULL THEN completed_at
                    ELSE NULL
                END
            WHERE id = %(ticket_id)s
            RETURNING id, device_id, problem, diagnosis, status,
                      repair_approved, created_at, completed_at
            """,
            {**changes.model_dump(), "ticket_id": ticket_id},
        ).fetchone()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket

class TicketItemCreate(BaseModel):
    service_id: int | None = None
    description: str | None = Field(default=None, min_length=1)
    quantity: int = Field(default=1, gt=0)
    unit_price: Decimal | None = Field(default=None, ge=0)


class TicketItem(TicketItemCreate):
    id: int
    ticket_id: int
    unit_price: Decimal


@app.post("/tickets/{ticket_id}/items", status_code=201)
def add_ticket_item(ticket_id: int, item: TicketItemCreate) -> TicketItem:
    try:
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
            return conn.execute(
                """
                INSERT INTO ticket_items
                    (ticket_id, service_id, description, quantity, unit_price)
                VALUES
                    (%(ticket_id)s, %(service_id)s, %(description)s, %(quantity)s,
                     COALESCE(%(unit_price)s,
                              (SELECT price FROM services WHERE id = %(service_id)s)))
                RETURNING id, ticket_id, service_id, description, quantity, unit_price
                """,
                {**item.model_dump(), "ticket_id": ticket_id},
            ).fetchone()
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="Ticket or service not found")
    except (psycopg.errors.NotNullViolation, psycopg.errors.CheckViolation):
        raise HTTPException(
            status_code=422,
            detail="Send a valid service_id, or a description and unit_price",
        )