import os
from decimal import Decimal

import psycopg
from fastapi import FastAPI
from psycopg.rows import dict_row
from pydantic import BaseModel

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
