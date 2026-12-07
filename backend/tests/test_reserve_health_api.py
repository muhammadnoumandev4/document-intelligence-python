from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_reserve_health_for_sample_reserve_study(sample_reserve_pdf):
    with sample_reserve_pdf.open("rb") as pdf:
        upload_response = client.post(
            "/documents/upload",
            files={
                "file": (sample_reserve_pdf.name, pdf, "application/pdf"),
            },
        )

    assert upload_response.status_code == 200
    document_id = upload_response.json()["id"]

    response = client.get(f"/documents/{document_id}/reserve-health")

    assert response.status_code == 200
    body = response.json()

    assert body["document_id"] == document_id
    assert body["component_count"] == 3
    assert body["parsed_balance_count"] == 3
    assert body["skipped_balance_count"] == 0
    assert body["source_pages"] == [2]
    assert body["total_current_cost"] == "72000.00"
    assert body["total_ideal_balance"] == "56800.00"
    assert body["total_current_fund_balance"] == "43000.00"
    assert body["total_monthly_contribution"] == "367.00"
    assert body["percent_funded"] == "75.7"
    assert body["funding_band"] == "strong"

    assert body["reported_percent_funded"]["raw_value"] == "76%"
    assert body["reported_percent_funded"]["page_number"] == 1
    assert body["budgeted_monthly_contribution"]["value"] == "300.00"
    assert body["recommended_monthly_contribution"]["value"] == "367.00"
    assert body["monthly_contribution_gap"] == "67.00"
    assert body["annual_contribution_gap"] == "804.00"

    assert body["upcoming_horizon_years"] == 5
    assert body["upcoming_component_count"] == 2
    assert body["upcoming_nonzero_cost_count"] == 2
    assert body["upcoming_current_cost_total"] == "60000.00"
    assert [
        (item["component_id"], item["component_name"], item["rul_years"])
        for item in body["upcoming_components"]
    ] == [
        ("205", "Lift pump - east", 0),
        ("101", "Courtyard paving", 3),
    ]


def test_reserve_health_for_non_reserve_document():
    docs = client.get("/documents").json()
    invoice = next(doc for doc in docs if doc["filename"] == "sample_invoice.pdf")

    response = client.get(f"/documents/{invoice['id']}/reserve-health")

    assert response.status_code == 200
    body = response.json()
    assert body["component_count"] == 0
    assert body["percent_funded"] is None
    assert body["upcoming_components"] == []


def test_reserve_health_for_missing_document():
    response = client.get("/documents/-1/reserve-health")

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


def test_reserve_health_response_is_documented():
    response = client.get("/openapi.json")
    schema = response.json()

    response_schema = (
        schema["paths"]["/documents/{document_id}/reserve-health"]
        ["get"]["responses"]["200"]
        ["content"]["application/json"]["schema"]
    )

    assert response_schema["$ref"] == "#/components/schemas/ReserveHealthResponse"
