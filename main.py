import os
from datetime import datetime
from decimal import Decimal

import psycopg
from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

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
    