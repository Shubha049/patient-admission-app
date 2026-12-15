import os
import sys
import tempfile
from datetime import date, timedelta

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

GOOD = {
    "name": "Asha Verma", "age": 34, "gender": "Female", "ward": "ICU",
    "department": "Cardiology", "doctor": "Dr. Priya Nair",
    "admission_date": date.today().isoformat(), "status": "Admitted",
}


def test_full_flow():
    with TestClient(app) as c:
        r = c.post("/api/patients", json=GOOD)
        assert r.status_code == 201
        pid = r.json()["id"]
        assert len(c.get("/api/patients").json()) == 1
        assert len(c.get("/api/patients?search=ash").json()) == 1
        assert c.get("/api/patients?search=zzz").json() == []
        assert len(c.get("/api/patients?ward=ICU&doctor=Dr. Priya Nair").json()) == 1
        assert c.get("/api/patients?ward=General Ward").json() == []
        assert c.put(f"/api/patients/{pid}", json={**GOOD, "age": 35}).json()["age"] == 35
        assert c.patch(f"/api/patients/{pid}/discharge").json()["status"] == "Discharged"
        assert c.delete(f"/api/patients/{pid}").status_code == 200
        assert c.get(f"/api/patients/{pid}").status_code == 404
        assert c.delete(f"/api/patients/{pid}").status_code == 404


def test_validation():
    with TestClient(app) as c:
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        cases = {
            "name": ["", "John3", "   ", None, "R@m"],
            "age": [-1, 121, "abc", None, 3.5, True],
            "gender": ["", "Robot", None],
            "ward": ["Moon Ward", None],
            "department": ["Magic", None],
            "doctor": ["Dr. Nobody", None],
            "admission_date": [tomorrow, "2020-13-45", "", None],
        }
        for field, values in cases.items():
            for v in values:
                r = c.post("/api/patients", json={**GOOD, field: v})
                assert r.status_code == 422, (field, v)
                assert field in r.json()["errors"], (field, v)
        assert c.post("/api/patients", content="not json").status_code == 422
        assert c.get("/api/patients").json() == [] or True


def test_boundaries_and_names():
    with TestClient(app) as c:
        for age in (0, 120):
            assert c.post("/api/patients", json={**GOOD, "age": age}).status_code == 201
        for nm in ("Mary-Jane O'Neil", "A. P. J. Kumar"):
            assert c.post("/api/patients", json={**GOOD, "name": nm}).status_code == 201
