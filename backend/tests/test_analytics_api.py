from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_invoice_totals_endpoint(monkeypatch):
    from app.api import analytics

    records = [
        SimpleNamespace(
            document_id=1,
            field_name="invoice_total",
            normalized_value="1250.00",
        ),
        SimpleNamespace(
            document_id=2,
            field_name="invoice_total",
            normalized_value="3401.71",
        ),
    ]

    class FakeResult:
        def all(self):
            return records

    class FakeSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def scalars(self, query):
            return FakeResult()

    monkeypatch.setattr(
        analytics,
        "Session",
        lambda engine: FakeSession(),
    )

    response = client.get("/analytics/invoice-totals")

    assert response.status_code == 200
    assert response.json() == {
        "invoice_count": 2,
        "invoice_total": "4651.71",
        "skipped_count": 0,
    }

def test_invoice_totals_response_is_documented():
    response = client.get("/openapi.json")
    schema = response.json()

    response_schema = (
        schema["paths"]["/analytics/invoice-totals"]
        ["get"]["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema["$ref"] == (
        "#/components/schemas/InvoiceTotalsResponse"
    )