# Patient Admission Management App

Hospital staff can add, view, search, filter, edit, discharge and delete admitted patients.

**Live link:**  https://patient-admission-app-87g1.onrender.com  
**Repo:** https://github.com/Shubha049/patient-admission-app.

## Tech stack
| Layer | Choice |
|---|---|
| Frontend | React 19 (Vite), plain CSS, responsive (mobile / tablet / desktop) |
| Backend | Python 3 + FastAPI (no Node.js) |
| Database | SQLite (file on disk, so data survives restarts) |

## Features
Add · list · filter by Ward/Department/Doctor · search by name · edit · delete (with confirmation) · mark Discharged.

## Validation (frontend **and** backend)
- Name: required, letters only (spaces, `.`, `-`, `'` allowed between words)
- Age: required, whole number 0–120
- Gender, Ward, Department, Doctor: required, must be from the list
- Admission date: required, valid date, not in the future
- Backend returns HTTP 422 with `{ "detail": "...", "errors": { "field": "message" } }`; the UI shows these under each field.

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/options` | dropdown lists |
| GET | `/api/patients?search=&ward=&department=&doctor=` | list / search / filter |
| POST | `/api/patients` | create |
| GET | `/api/patients/{id}` | read one |
| PUT | `/api/patients/{id}` | update |
| PATCH | `/api/patients/{id}/discharge` | mark discharged |
| DELETE | `/api/patients/{id}` | delete |

## Run locally
```bash
# 1. Backend (http://localhost:8000)
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 2. Frontend (http://localhost:5173, proxies /api to the backend)
cd frontend
npm install
npm run dev
```
Run backend tests: `cd backend && pytest`

## Deploy (single service)
The backend also serves the built React app, so one deployment gives the full app.
```bash
docker build -t patient-app .
docker run -p 8000:8000 -v patient-data:/data patient-app   # open http://localhost:8000
```
`render.yaml` is included for Render (Docker). Mount a persistent disk at `/data` (`DB_PATH=/data/patients.db`) so data survives restarts. No secrets are used or required.

## Screenshots
| Desktop | Mobile |
|---|---|
| ![desktop](screenshots/desktop-list.png) | ![mobile](screenshots/mobile-list.png) |
| ![validation](screenshots/add-validation.png) | ![delete](screenshots/delete-confirm.png) |

Tablet: ![tablet](screenshots/tablet-list.png)
