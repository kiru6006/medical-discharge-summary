import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_v2_2_summary_generation_priorities_and_formats():
    # 1. Register a test patient with acute CAD
    reg_payload = {
        "name": "Arjun Singhania",
        "age": 58,
        "gender": "Male",
        "blood_group": "A+",
        "phone": "+91-9876543210",
        "email": "arjun.singhania@example.com",
        "address": "42 Malabar Hill, Mumbai",
        "emergency_contact_name": "Kavita Singhania",
        "emergency_contact_phone": "+91-9876543211",
        "referring_doctor": "Dr. V. Mehta",
        "referring_hospital": "Bombay Hospital",
        "insurance_provider": "Star Health",
        "insurance_policy_number": "SH-2026-99112",
        "chief_complaint": "Acute severe substernal chest heaviness radiating to left shoulder (STEMI)"
    }
    reg_res = client.post("/api/v1/patients/register", json=reg_payload)
    assert reg_res.status_code == 201, reg_res.text
    enc_id = reg_res.json()["encounter"]["id"]

    # 2. Generate Discharge Summary
    gen_res = client.post(f"/api/v1/encounters/{enc_id}/summary/generate", json={"encounter_id": enc_id})
    assert gen_res.status_code == 200, gen_res.text
    gen_data = gen_res.json()
    summary_id = gen_data["summary_id"]
    sections = gen_data["sections"]

    # Check sections have priority and format
    sec_map = {s["section_key"]: s for s in sections}
    assert "primary_diagnosis" in sec_map
    assert sec_map["primary_diagnosis"]["priority"] == "critical"
    assert sec_map["primary_diagnosis"]["section_format"] == "text"

    assert "medications_at_discharge" in sec_map
    assert sec_map["medications_at_discharge"]["priority"] == "critical"
    assert sec_map["medications_at_discharge"]["section_format"] == "table"

    assert "procedures" in sec_map
    assert sec_map["procedures"]["priority"] == "high"
    assert sec_map["procedures"]["section_format"] == "structured_form"

    assert "hospital_course" in sec_map
    assert sec_map["hospital_course"]["priority"] == "medium"

    assert "condition_at_discharge" in sec_map
    assert sec_map["condition_at_discharge"]["priority"] == "standard"

    # Check critical alerts
    detail_res = client.get(f"/api/v1/summaries/{summary_id}")
    assert detail_res.status_code == 200
    detail_data = detail_res.json()
    assert "critical_alerts" in detail_data
    alerts = detail_data["critical_alerts"]
    assert len(alerts) >= 1
    categories = [a["category"] for a in alerts]
    assert "lab_critical" in categories or "guideline_gap" in categories


def test_v2_2_verify_flag_resolution_and_auto_demotion():
    # 1. Register a test patient
    reg_res = client.post("/api/v1/patients/register", json={
        "name": "Meera Nambiar",
        "age": 64,
        "gender": "Female",
        "blood_group": "O+",
        "chief_complaint": "Exertional dyspnea and atypical angina"
    })
    assert reg_res.status_code == 201
    enc_id = reg_res.json()["encounter"]["id"]

    # 2. Generate summary
    gen_res = client.post(f"/api/v1/encounters/{enc_id}/summary/generate", json={"encounter_id": enc_id})
    summary_id = gen_res.json()["summary_id"]

    # 3. Add a [VERIFY] tag to a standard priority section (e.g. follow_up_plan)
    patch_res = client.patch(
        f"/api/v1/summaries/{summary_id}/sections/follow_up_plan",
        json={"content": "Follow up in OPD after 2 weeks. [VERIFY: Confirm post-discharge creatinine check date]"}
    )
    assert patch_res.status_code == 200
    sec_data = patch_res.json()
    assert sec_data["priority"] == "critical"  # Auto-promoted!
    assert sec_data["auto_promoted"] is True
    assert "verify_required" in sec_data["flags"]

    # Verify summary reports unresolved flag in critical alerts
    sum_res = client.get(f"/api/v1/summaries/{summary_id}")
    alerts = sum_res.json()["critical_alerts"]
    verify_alerts = [a for a in alerts if a["category"] == "verify_flag"]
    assert len(verify_alerts) == 1
    assert "1 Unresolved [VERIFY] Flag" in verify_alerts[0]["label"]

    # 4. Resolve the flag via verify-flag endpoint
    resolve_res = client.post(
        f"/api/v1/summaries/{summary_id}/sections/follow_up_plan/verify-flag",
        json={
            "flag_text": "[VERIFY: Confirm post-discharge creatinine check date]",
            "resolution_note": "Serum Creatinine check confirmed for Day 14."
        }
    )
    assert resolve_res.status_code == 200
    resolved_data = resolve_res.json()
    assert resolved_data["remaining_flags"] == []
    assert resolved_data["auto_promoted"] is False
    assert resolved_data["priority"] == "standard"  # Demoted back to natural lane!
    assert "Serum Creatinine check confirmed" in resolved_data["content"]

    # 5. Summary should now have 0 verify flags and allow approval
    appr_res = client.post(f"/api/v1/summaries/{summary_id}/approve", json={"approved_by": "Dr. K. S. Sharma"})
    assert appr_res.status_code == 200
    assert appr_res.json()["status"] == "approved"
