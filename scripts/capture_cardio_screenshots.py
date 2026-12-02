import asyncio
import os
from playwright.async_api import async_playwright

BASE_URL = "http://localhost:5178"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "screenshots")

async def capture_all():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 960},
            device_scale_factor=2
        )
        page = await context.new_page()

        # 1. UC-00: Clinical Dashboard
        print("Capturing UC-00: Cardiology Clinical Dashboard...")
        await page.goto(f"{BASE_URL}/", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc00_cardiology_dashboard.png")

        # 2. UC-01: Document Upload & Dual OCR
        print("Capturing UC-01: Document Upload & Dual OCR Parser...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=documents", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc01_document_upload_ocr.png")

        # 3. UC-02: Structured 11-Section Discharge Summary
        print("Capturing UC-02: Structured 11-Section Discharge Summary...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=summary", wait_until="networkidle")
        await page.wait_for_timeout(1500)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc02_ai_discharge_summary.png")

        # 4. UC-03: Clinical Timeline
        print("Capturing UC-03: Longitudinal Clinical Milestone Timeline...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=timeline", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc03_clinical_timeline.png")

        # 5. UC-04: Longitudinal Visit Compare
        print("Capturing UC-04: Longitudinal Visit & Echo EF Trend Comparison...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891/compare", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc04_longitudinal_visit_compare.png")

        # 6. UC-06: Medication Reconciliation
        print("Capturing UC-06: Medication Reconciliation & Active Drug Regimen...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=medications", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc06_medication_reconciliation.png")

        # 7. UC-07: Grounded Evidence & Citations (Scroll down into cards)
        print("Capturing UC-07: Evidence Grounding & Sentence Citations...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=summary", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.evaluate("document.querySelector('main').scrollTop = 420")
        await page.wait_for_timeout(600)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc07_evidence_citations.png")

        # 8. UC-08: Doctor Review & Inline Card Editing
        print("Capturing UC-08: Doctor Review & Inline Card Editing...")
        # Click the edit button on the first card
        edit_btn = page.locator("button:has-text('Edit')").first
        if await edit_btn.is_visible():
            await edit_btn.click()
            await page.wait_for_timeout(600)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc08_doctor_approval_gate.png")

        # 9. UC-09: Immutable Audit Trail
        print("Capturing UC-09: Immutable Clinical Audit Trail...")
        await page.goto(f"{BASE_URL}/audit", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc09_clinical_audit_trail.png")

        # 10. UC-10: Patient Registration Portal
        print("Capturing UC-10: First-Time Patient Registration Portal...")
        await page.goto(f"{BASE_URL}/patients/register", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc10_patient_registration.png")

        # 11. UC-11: External Records & Hospital Provenance
        print("Capturing UC-11: External Records Intake & Hospital Source Badging...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=history", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc11_external_hospital_intake.png")

        # 12. UC-12: Physical Examination
        print("Capturing UC-12: Physical Examination & Cardiology Assessment...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc12_outpatient_physical_exam.png")

        # 13. UC-13: Quantitative Cardiology Lab Panel
        print("Capturing UC-13: Quantitative Cardiology Biomarkers & Lab Panel...")
        await page.goto(f"{BASE_URL}/patients/MRN-2026-0891?tab=labs", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=f"{OUTPUT_DIR}/uc13_cardiology_lab_panel.png")

        await browser.close()
        print(f"All clinical use-case screenshots successfully captured to {OUTPUT_DIR}!")

if __name__ == "__main__":
    asyncio.run(capture_all())
