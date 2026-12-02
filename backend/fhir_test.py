import requests

BASE = "https://hapi.fhir.org/baseR4"

resp = requests.get(
    f"{BASE}/Patient",
    params={"_count": 5, "_format": "json"},
    timeout=30,
)
print("Status code:", resp.status_code)

bundle = resp.json()
print("Resource type:", bundle["resourceType"])

for entry in bundle.get("entry", []):
    p = entry["resource"]
    print("ID:", p.get("id"), "| Gender:", p.get("gender"), "| Born:", p.get("birthDate"))