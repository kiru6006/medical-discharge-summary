"""
Hospital Source Detection Service (v2.5)
Scans document text streams (headers, letterheads, lab footers) for Indian hospital
names, healthcare systems, diagnostic networks, and locations.
"""

import re
from typing import Dict, Any, Optional, Tuple, List

# Major Indian Healthcare Institutions & Hospital Systems
HOSPITAL_PATTERNS: List[Dict[str, Any]] = [
    {
        "name": "Apollo Hospitals",
        "patterns": [r"apollo\s+hospitals?", r"apollo\s+speciality", r"apollo\s+heart", r"apollo\s+clinic"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "Fortis Healthcare",
        "patterns": [r"fortis\s+hospital", r"fortis\s+healthcare", r"fortis\s+escorts", r"fortis\s+maldir"],
        "type": "corporate_chain",
        "default_city": "Delhi",
    },
    {
        "name": "Max Healthcare",
        "patterns": [r"max\s+healthcare", r"max\s+super\s+speciality", r"max\s+hospital", r"max\s+smart\s+super"],
        "type": "corporate_chain",
        "default_city": "Delhi",
    },
    {
        "name": "Manipal Hospitals",
        "patterns": [r"manipal\s+hospitals?", r"manipal\s+heart\s+institute", r"manipal\s+health\s+enterprises"],
        "type": "corporate_chain",
        "default_city": "Bengaluru",
    },
    {
        "name": "Narayana Health",
        "patterns": [r"narayana\s+health", r"narayana\s+hrudayalaya", r"narayana\s+institute\s+of\s+cardiac"],
        "type": "corporate_chain",
        "default_city": "Bengaluru",
    },
    {
        "name": "Medanta - The Medicity",
        "patterns": [r"medanta", r"the\s+medicity", r"medanta\s+heart\s+institute"],
        "type": "corporate_chain",
        "default_city": "Gurugram",
    },
    {
        "name": "SIMS Hospital",
        "patterns": [r"sims\s+hospitals?", r"srm\s+institutes\s+for\s+medical\s+science"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "MIOT International",
        "patterns": [r"miot\s+international", r"miot\s+hospitals?"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "Madras Medical Mission",
        "patterns": [r"madras\s+medical\s+mission", r"mmm\s+hospital", r"institute\s+of\s+cardio-?vascular\s+diseases\s+mmm"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "Frontier Lifeline Hospital",
        "patterns": [r"frontier\s+lifeline", r"dr\.\s*k\.?m\.?\s*cherian\s+heart\s+foundation"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "Sri Ramachandra Medical Centre",
        "patterns": [r"sri\s+ramachandra", r"srmc\s+hospital"],
        "type": "medical_college",
        "default_city": "Chennai",
    },
    {
        "name": "Kauvery Hospital",
        "patterns": [r"kauvery\s+hospitals?", r"kauvery\s+heart\s+city"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "MGM Healthcare",
        "patterns": [r"mgm\s+healthcare", r"mgm\s+hospital"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "Gleneagles Global Health City",
        "patterns": [r"gleneagles\s+global", r"global\s+hospitals?", r"global\s+health\s+city"],
        "type": "corporate_chain",
        "default_city": "Chennai",
    },
    {
        "name": "Christian Medical College (CMC)",
        "patterns": [r"christian\s+medical\s+college", r"cmc\s+vellore"],
        "type": "medical_college",
        "default_city": "Vellore",
    },
    {
        "name": "AIIMS",
        "patterns": [r"all\s+india\s+institute\s+of\s+medical\s+sciences", r"aiims"],
        "type": "government",
        "default_city": "New Delhi",
    },
    {
        "name": "PGIMER",
        "patterns": [r"postgraduate\s+institute\s+of\s+medical\s+education", r"pgimer", r"pgi\s+chandigarh"],
        "type": "government",
        "default_city": "Chandigarh",
    },
    {
        "name": "Jayadeva Institute of Cardiovascular Sciences",
        "patterns": [r"sri\s+jayadeva\s+institute", r"jayadeva\s+cardiology"],
        "type": "government",
        "default_city": "Bengaluru",
    },
    {
        "name": "Care Hospitals",
        "patterns": [r"care\s+hospitals?", r"care\s+heart\s+institute"],
        "type": "corporate_chain",
        "default_city": "Hyderabad",
    },
    {
        "name": "KIMS Hospitals",
        "patterns": [r"kims\s+hospitals?", r"krishna\s+institute\s+of\s+medical\s+sciences"],
        "type": "corporate_chain",
        "default_city": "Hyderabad",
    },
    {
        "name": "Yashoda Hospitals",
        "patterns": [r"yashoda\s+hospitals?", r"yashoda\s+super\s+speciality"],
        "type": "corporate_chain",
        "default_city": "Hyderabad",
    },
    {
        "name": "Aster DM Healthcare",
        "patterns": [r"aster\s+dm\s+healthcare", r"aster\s+medcity", r"aster\s+cmi", r"aster\s+mims"],
        "type": "corporate_chain",
        "default_city": "Kochi",
    },
    {
        "name": "Amrita Hospital",
        "patterns": [r"amrita\s+institute\s+of\s+medical\s+sciences", r"amrita\s+hospital", r"aims\s+kochi"],
        "type": "medical_college",
        "default_city": "Kochi",
    },
    {
        "name": "Lilavati Hospital",
        "patterns": [r"lilavati\s+hospital", r"lilavati\s+cardiac"],
        "type": "corporate_chain",
        "default_city": "Mumbai",
    },
    {
        "name": "Kokilaben Dhirubhai Ambani Hospital",
        "patterns": [r"kokilaben", r"kda\s+hospital"],
        "type": "corporate_chain",
        "default_city": "Mumbai",
    },
    {
        "name": "Sir Ganga Ram Hospital",
        "patterns": [r"sir\s+ganga\s+ram\s+hospital", r"sgrh"],
        "type": "corporate_chain",
        "default_city": "New Delhi",
    },
    # Diagnostic Lab Chains
    {
        "name": "Thyrocare Technologies",
        "patterns": [r"thyrocare", r"aarogyam"],
        "type": "diagnostic_center",
        "default_city": "Mumbai",
    },
    {
        "name": "Dr. Lal PathLabs",
        "patterns": [r"dr\.?\s*lal\s+path\s*labs?", r"lal\s+pathlabs?"],
        "type": "diagnostic_center",
        "default_city": "Delhi",
    },
    {
        "name": "Metropolis Healthcare",
        "patterns": [r"metropolis\s+healthcare", r"metropolis\s+lab"],
        "type": "diagnostic_center",
        "default_city": "Mumbai",
    },
    {
        "name": "Agilus Diagnostics (SRL)",
        "patterns": [r"agilus\s+diagnostics?", r"srl\s+diagnostics?", r"srl\s+limited"],
        "type": "diagnostic_center",
        "default_city": "Mumbai",
    },
    {
        "name": "Neuberg Diagnostics",
        "patterns": [r"neuberg\s+diagnostics?", r"neuberg\s+ehrlich"],
        "type": "diagnostic_center",
        "default_city": "Chennai",
    },
    {
        "name": "Vijaya Diagnostic Centre",
        "patterns": [r"vijaya\s+diagnostic", r"vijaya\s+health\s+care"],
        "type": "diagnostic_center",
        "default_city": "Hyderabad",
    }
]

INDIAN_CITIES = [
    "Chennai", "Bengaluru", "Bangalore", "Hyderabad", "Mumbai", "New Delhi", "Delhi",
    "Kolkata", "Kochi", "Cochin", "Coimbatore", "Madurai", "Pune", "Ahmedabad",
    "Chandigarh", "Vellore", "Jaipur", "Lucknow", "Gurugram", "Gurgaon", "Noida",
    "Thiruvananthapuram", "Trivandrum", "Mysore", "Mangalore", "Trichy", "Salem",
    "Pondicherry", "Puducherry", "Visakhapatnam", "Vijayawada", "Kozhikode", "Calicut"
]

def detect_hospital_source(
    raw_text: str,
    home_hospital_name: str = "Apollo Hospitals",
    home_hospital_city: str = "Chennai"
) -> Dict[str, Any]:
    """
    Detects hospital source name, city, type, and whether it's an external record.
    Scans the first 2,000 characters (header/letterhead) and last 1,000 characters (footer).
    """
    if not raw_text:
        return {
            "hospital_name": home_hospital_name,
            "hospital_city": home_hospital_city,
            "hospital_type": "corporate_chain",
            "is_external": False,
            "confidence": 0.5,
            "detection_method": "default_home"
        }

    # Focus inspection window on headers and footers
    header_snippet = raw_text[:2000]
    footer_snippet = raw_text[-1000:] if len(raw_text) > 2000 else ""
    scan_text = f"{header_snippet}\n{footer_snippet}".lower()

    # 1. Match against known hospital patterns
    for h in HOSPITAL_PATTERNS:
        for pat in h["patterns"]:
            if re.search(pat, scan_text, re.IGNORECASE):
                detected_name = h["name"]
                detected_type = h["type"]
                detected_city = h.get("default_city")

                # Check if specific city is mentioned in context
                for city in INDIAN_CITIES:
                    if re.search(r'\b' + re.escape(city.lower()) + r'\b', scan_text):
                        detected_city = city
                        break

                # Determine whether it's external compared to home hospital
                is_home = (home_hospital_name.lower() in detected_name.lower()) or (detected_name.lower() in home_hospital_name.lower())

                return {
                    "hospital_name": detected_name,
                    "hospital_city": detected_city,
                    "hospital_type": detected_type,
                    "is_external": not is_home,
                    "confidence": 0.95,
                    "detection_method": "regex_header"
                }

    # 2. Heuristic fallback for generic "Hospital" or "Medical Centre" in top lines
    lines = [l.strip() for l in header_snippet.split("\n") if l.strip()][:8]
    for line in lines:
        if re.search(r'\b(hospital|medical centre|clinic|heart institute|speciality centre|diagnostics)\b', line, re.IGNORECASE):
            # Clean up line as name
            cleaned_name = re.sub(r'[^a-zA-Z0-9\s.,&-]', '', line)[:100].strip()
            if len(cleaned_name) >= 5:
                detected_city = None
                for city in INDIAN_CITIES:
                    if city.lower() in scan_text:
                        detected_city = city
                        break

                is_home = home_hospital_name.lower() in cleaned_name.lower()
                return {
                    "hospital_name": cleaned_name.title(),
                    "hospital_city": detected_city,
                    "hospital_type": "private_clinic",
                    "is_external": not is_home,
                    "confidence": 0.75,
                    "detection_method": "heuristic_header"
                }

    # 3. Default to configured home hospital
    return {
        "hospital_name": home_hospital_name,
        "hospital_city": home_hospital_city,
        "hospital_type": "corporate_chain",
        "is_external": False,
        "confidence": 0.6,
        "detection_method": "default_home"
    }
