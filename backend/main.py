"""Patient Admission Management API (FastAPI + SQLite)."""
import os
import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import date
from typing import Optional

from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "patients.db"))

GENDERS = ["Male", "Female", "Other"]
WARDS = ["General Ward", "ICU", "Maternity Ward", "Pediatric Ward", "Emergency Ward"]
DEPARTMENTS = ["Cardiology", "Neurology", "Orthopedics", "Pediatrics", "General Medicine", "Gynecology"]
DOCTORS = ["Dr. Anil Sharma", "Dr. Priya Nair", "Dr. Rahul Mehta", "Dr. Sneha Iyer", "Dr. Vikram Singh"]
STATUSES = ["Admitted", "Discharged"]

# Letters only, with single spaces / hyphens / apostrophes / dots between words (e.g. "Mary-Jane O'Neil")
NAME_RE = re.compile(r"^[A-Za-z]+(?:[ .'-]+[A-Za-z]+)*\.?$")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                ward TEXT NOT NULL,
                department TEXT NOT NULL,
                doctor TEXT NOT NULL,
                admission_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Admitted'
            )"""
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Patient Admission API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def validate_patient(data):
    """Validate a raw payload. Returns (clean, errors) where errors maps field -> message."""
    errors, clean = {}, {}
    if not isinstance(data, dict):
        return clean, {"body": "Request body must be a JSON object."}

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "Name is required."
    else:
        name = re.sub(r"\s+", " ", name.strip())
        if not NAME_RE.match(name):
            errors["name"] = "Name must contain letters only."
        elif len(name) > 100:
            errors["name"] = "Name must be at most 100 characters."
        else:
            clean["name"] = name

    age = data.get("age")
    if age is None or (isinstance(age, str) and not age.strip()):
        errors["age"] = "Age is required."
    else:
        age_val = None
        if isinstance(age, bool):
            pass
        elif isinstance(age, int):
            age_val = age
        elif isinstance(age, float) and age.is_integer():
            age_val = int(age)
        elif isinstance(age, str) and re.fullmatch(r"-?\d+", age.strip()):
            age_val = int(age.strip())
        if age_val is None:
            errors["age"] = "Age must be a whole number."
        elif not 0 <= age_val <= 120:
            errors["age"] = "Age must be between 0 and 120."
        else:
            clean["age"] = age_val

    for field, options, label in [
        ("gender", GENDERS, "Gender"),
        ("ward", WARDS, "Ward"),
        ("department", DEPARTMENTS, "Department"),
        ("doctor", DOCTORS, "Doctor"),
    ]:
        v = data.get(field)
        if v is None or (isinstance(v, str) and not v.strip()):
            errors[field] = f"{label} is required."
        elif v not in options:
            errors[field] = f"{label} must be one of: {', '.join(options)}."
        else:
            clean[field] = v

    ad = data.get("admission_date")
    if not isinstance(ad, str) or not ad.strip():
        errors["admission_date"] = "Admission date is required."
    else:
        try:
            d = date.fromisoformat(ad.strip())
            if d > date.today():
                errors["admission_date"] = "Admission date cannot be in the future."
            else:
                clean["admission_date"] = d.isoformat()
        except ValueError:
            errors["admission_date"] = "Admission date must be a valid date (YYYY-MM-DD)."

    status = data.get("status", "Admitted")
    if status not in STATUSES:
        errors["status"] = f"Status must be one of: {', '.join(STATUSES)}."
    else:
        clean["status"] = status

    return clean, errors


def bad_request(errors):
    return JSONResponse(
        status_code=422,
        content={"detail": "Validation failed. Please correct the highlighted fields.", "errors": errors},
    )


@app.exception_handler(RequestValidationError)
async def malformed_body(_: Request, exc: RequestValidationError):
    return bad_request({"body": "Request body must be valid JSON."})


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "errors": {}})


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/options")
def options():
    return {
        "genders": GENDERS,
        "wards": WARDS,
        "departments": DEPARTMENTS,
        "doctors": DOCTORS,
        "statuses": STATUSES,
    }


@app.get("/api/patients")
def list_patients(
    search: Optional[str] = Query(None),
    ward: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    doctor: Optional[str] = Query(None),
):
    sql, params = "SELECT * FROM patients WHERE 1=1", []
    if search and search.strip():
        sql += " AND name LIKE ? ESCAPE '\\'"
        like = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params.append(f"%{like}%")
    for col, val in (("ward", ward), ("department", department), ("doctor", doctor)):
        if val:
            sql += f" AND {col} = ?"
            params.append(val)
    sql += " ORDER BY admission_date DESC, id DESC"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def fetch_or_404(conn, patient_id):
    row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return row


@app.post("/api/patients", status_code=201)
def create_patient(payload=Body(...)):
    clean, errors = validate_patient(payload)
    if errors:
        return bad_request(errors)
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO patients (name, age, gender, ward, department, doctor, admission_date, status)
               VALUES (:name, :age, :gender, :ward, :department, :doctor, :admission_date, :status)""",
            clean,
        )
        return dict(fetch_or_404(conn, cur.lastrowid))


@app.get("/api/patients/{patient_id}")
def get_patient(patient_id: int):
    with get_conn() as conn:
        return dict(fetch_or_404(conn, patient_id))


@app.put("/api/patients/{patient_id}")
def update_patient(patient_id: int, payload=Body(...)):
    with get_conn() as conn:
        fetch_or_404(conn, patient_id)
        clean, errors = validate_patient(payload)
        if errors:
            return bad_request(errors)
        conn.execute(
            """UPDATE patients SET name=:name, age=:age, gender=:gender, ward=:ward, department=:department,
               doctor=:doctor, admission_date=:admission_date, status=:status WHERE id=:id""",
            {**clean, "id": patient_id},
        )
        return dict(fetch_or_404(conn, patient_id))


@app.patch("/api/patients/{patient_id}/discharge")
def discharge_patient(patient_id: int):
    with get_conn() as conn:
        fetch_or_404(conn, patient_id)
        conn.execute("UPDATE patients SET status = 'Discharged' WHERE id = ?", (patient_id,))
        return dict(fetch_or_404(conn, patient_id))


@app.delete("/api/patients/{patient_id}")
def delete_patient(patient_id: int):
    with get_conn() as conn:
        fetch_or_404(conn, patient_id)
        conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    return {"detail": "Patient deleted."}


# --- Serve the built React app (single-service deployment) ---
from fastapi.staticfiles import StaticFiles  # noqa: E402

FRONTEND_DIST = os.environ.get(
    "FRONTEND_DIST", os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
)
if os.path.isdir(FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
