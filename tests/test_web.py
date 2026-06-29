"""Tests for the web layer using FastAPI's TestClient."""

from __future__ import annotations

import io

import openpyxl
import pytest

from fastapi.testclient import TestClient

from web.app import create_app


def _sample_workbook_bytes() -> bytes:
    wb = openpyxl.Workbook()
    a = wb.active
    a.title = "Assumptions"
    a["A1"], a["B1"] = "Discount Rate", 0.08
    cf = wb.create_sheet("Cashflow")
    cf["A1"], cf["B1"] = "Net Cash Flow", 100
    cf["B2"] = "='Ghost'!A1"  # broken ref -> guarantees an issue
    wb.create_sheet("Returns")["A1"] = "Project IRR"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app())


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_index_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "AI Financial Model Reviewer" in res.text


def test_review_returns_structured_json(client):
    files = {
        "file": (
            "model.xlsx",
            _sample_workbook_bytes(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    }
    res = client.post("/api/review", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["workbook_path"] == "model.xlsx"
    assert data["summary"]["validators_run"] == 5
    validators = {r["validator"] for r in data["results"]}
    assert validators == {
        "structure",
        "consistency",
        "assumptions",
        "returns",
        "hygiene",
    }


def test_review_rejects_bad_extension(client):
    files = {"file": ("notes.txt", b"hello", "text/plain")}
    res = client.post("/api/review", files=files)
    assert res.status_code == 400
    assert "Unsupported file type" in res.json()["error"]
