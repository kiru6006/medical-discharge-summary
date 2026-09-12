# Indian Brand Name to Generic Drug Mapping
INDIAN_BRAND_MAP: dict[str, str] = {
    "ecosprin": "Aspirin",
    "clopivas": "Clopidogrel",
    "metolar": "Metoprolol",
    "metolar xr": "Metoprolol Succinate",
    "telma": "Telmisartan",
    "telma-h": "Telmisartan + Hydrochlorothiazide",
    "telma h": "Telmisartan + Hydrochlorothiazide",
    "amlong": "Amlodipine",
    "atorva": "Atorvastatin",
    "rosuvas": "Rosuvastatin",
    "cardivas": "Carvedilol",
    "ramistar": "Ramipril",
    "enoxion": "Enoxaparin",
    "acitrom": "Nicoumalone (Acenocoumarol)",
    "warfarin intas": "Warfarin",
    "deplatt": "Clopidogrel",
    "deplatt a": "Clopidogrel + Aspirin",
    "prasita": "Prasugrel",
    "brilinta": "Ticagrelor",
    "udapa": "Ticagrelor",
    "concor": "Bisoprolol",
    "dilzem": "Diltiazem",
    "arkamin": "Clonidine",
    "nitrocontin": "Nitroglycerin SR",
    "sorbitrate": "Isosorbide Dinitrate",
    "lasix": "Furosemide",
    "dytor": "Torsemide",
    "aldactone": "Spironolactone",
    "cordarone": "Amiodarone",
    "lanoxin": "Digoxin",
    "eliquis": "Apixaban",
    "xarelto": "Rivaroxaban",
    "pradaxa": "Dabigatran",
    "pantocid": "Pantoprazole",
    "pan": "Pantoprazole",
    "glycomet": "Metformin",
    "janumet": "Sitagliptin + Metformin",
    "forxiga": "Dapagliflozin",
    "jardiance": "Empagliflozin",
}

# Common abbreviations in Indian Cardiology records
MEDICAL_ABBREVIATIONS: dict[str, str] = {
    "S/P": "Status Post",
    "C/O": "Complaining Of",
    "H/O": "History Of",
    "K/C/O": "Known Case Of",
    "N/V/D": "Nausea/Vomiting/Diarrhea",
    "SOB": "Shortness of Breath",
    "GRBS": "Glucometer Random Blood Sugar",
    "OD": "Once Daily",
    "BD": "Twice Daily",
    "TID": "Three Times Daily",
    "QID": "Four Times Daily",
    "SOS": "As Needed",
    "HS": "At Bedtime",
    "AC": "Before Meals",
    "PC": "After Meals",
    "BBF": "Before Breakfast",
    "CAD": "Coronary Artery Disease",
    "ACS": "Acute Coronary Syndrome",
    "STEMI": "ST-Elevation Myocardial Infarction",
    "NSTEMI": "Non-ST-Elevation Myocardial Infarction",
    "UA": "Unstable Angina",
    "CHF": "Congestive Heart Failure",
    "AF": "Atrial Fibrillation",
    "VT": "Ventricular Tachycardia",
    "PCI": "Percutaneous Coronary Intervention",
    "CABG": "Coronary Artery Bypass Grafting",
    "PTCA": "Percutaneous Transluminal Coronary Angioplasty",
    "DES": "Drug-Eluting Stent",
    "BMS": "Bare-Metal Stent",
    "LAD": "Left Anterior Descending",
    "LCX": "Left Circumflex",
    "RCA": "Right Coronary Artery",
    "LMCA": "Left Main Coronary Artery",
    "EF": "Ejection Fraction",
    "LVEF": "Left Ventricular Ejection Fraction",
    "RWMA": "Regional Wall Motion Abnormality",
    "TIMI": "Thrombolysis In Myocardial Infarction",
    "DAPT": "Dual Antiplatelet Therapy",
}


def resolve_generic_name(drug_name: str) -> str:
    """Resolve brand name to Indian generic drug name."""
    clean = drug_name.strip().lower()
    # Remove dosage numbers like "80mg", "50", "tab.", "inj."
    words = [w for w in clean.replace("tab.", "").replace("inj.", "").replace("cap.", "").split() if not any(c.isdigit() for c in w)]
    base_name = " ".join(words)

    if base_name in INDIAN_BRAND_MAP:
        return INDIAN_BRAND_MAP[base_name]

    for brand, generic in INDIAN_BRAND_MAP.items():
        if brand in clean:
            return generic

    return drug_name.title()
