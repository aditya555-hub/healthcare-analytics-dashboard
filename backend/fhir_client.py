import requests

BASE = "https://hapi.fhir.org/baseR4"


def _get(resource, params):
    """Send one GET request to the FHIR server and return the JSON."""
    r = requests.get(
        f"{BASE}/{resource}",
        params={**params, "_format": "json"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def fetch_patients(count=50):
    """Fetch the most recently updated patients."""
    bundle = _get("Patient", {"_count": count, "_sort": "-_lastUpdated"})
    rows = []
    for entry in bundle.get("entry", []):
        p = entry["resource"]
        name = (p.get("name") or [{}])[0]
        full_name = (
            " ".join(name.get("given", [])) + " " + name.get("family", "")
        ).strip()
        rows.append(
            {
                "patient_id": p.get("id"),
                "name": full_name or "Unknown",
                "gender": p.get("gender"),
                "birth_date": p.get("birthDate"),
                "last_updated": p.get("meta", {}).get("lastUpdated"),
            }
        )
    return rows


def fetch_conditions(count=50):
    """Fetch the most recently updated conditions (diagnoses)."""
    bundle = _get("Condition", {"_count": count, "_sort": "-_lastUpdated"})
    rows = []
    for entry in bundle.get("entry", []):
        c = entry["resource"]
        code = c.get("code") or {}
        coding = (code.get("coding") or [{}])[0]
        status = ((c.get("clinicalStatus") or {}).get("coding") or [{}])[0]
        rows.append(
            {
                "condition_id": c.get("id"),
                "patient_ref": (c.get("subject") or {}).get("reference"),
                "condition_name": code.get("text") or coding.get("display"),
                "status": status.get("code"),
                "recorded_date": c.get("recordedDate") or c.get("onsetDateTime"),
                "last_updated": c.get("meta", {}).get("lastUpdated"),
            }
        )
    return rows