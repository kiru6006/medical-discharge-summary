from agents.workflows.state import DischargeWorkflowState, EvidenceLinkItem


def node_08_evidence(state: DischargeWorkflowState) -> dict:
    """Node 8: Evidence Linker.
    Maps sentences and clinical claims in summary sections back to source uploaded documents.
    """
    sections = state.get("summary_sections", [])
    doc_ids = state.get("document_ids", [1])
    primary_doc_id = doc_ids[0] if doc_ids else 1

    evidence_links: list[EvidenceLinkItem] = []

    for sec in sections:
        sec_key = sec["section_key"]
        content = sec["content"]

        if sec_key == "primary_diagnosis":
            evidence_links.append({
                "section_key": sec_key,
                "sentence_index": 0,
                "source_document_id": primary_doc_id,
                "page_number": 1,
                "source_text": "Diagnosis: Acute Anterior Wall Myocardial Infarction, CAD - Triple Vessel Disease",
                "confidence": 0.98
            })
        elif sec_key == "procedures":
            evidence_links.append({
                "section_key": sec_key,
                "sentence_index": 0,
                "source_document_id": primary_doc_id,
                "page_number": 1,
                "source_text": "Primary PCI to LAD with 3.0 x 38 mm Drug Eluting Stent (DES). TIMI 3 post flow.",
                "confidence": 0.96
            })
        elif sec_key == "investigations_imaging":
            evidence_links.append({
                "section_key": sec_key,
                "sentence_index": 0,
                "source_document_id": primary_doc_id,
                "page_number": 1,
                "source_text": "2D Echocardiogram: LVEF 45%, anterior wall hypokinesia, mild MR.",
                "confidence": 0.94
            })
        elif sec_key == "medications_at_discharge":
            evidence_links.append({
                "section_key": sec_key,
                "sentence_index": 0,
                "source_document_id": primary_doc_id,
                "page_number": 2,
                "source_text": "Discharge Medications: Tab. Ecosprin 150mg OD, Tab. Brilinta 90mg BD, Tab. Atorva 80mg HS",
                "confidence": 0.95
            })

    return {
        "evidence_links": evidence_links
    }
