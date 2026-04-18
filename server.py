import os, requests
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
CD = "https://api.crustdata.com"
H = {"Authorization": f"Token {os.environ['CRUSTDATA_API_KEY']}"}

class Pitch(BaseModel):
    stage: str
    sector: str
    geo: str

@app.post("/match")
def match(p: Pitch):
    # partners at VC firms investing in this sector
    partners = requests.post(f"{CD}/person/search", json={
        "titles": ["Partner", "General Partner", "Principal"],
        "industry": "Venture Capital",
        "keywords": p.sector,
        "location": p.geo,
        "limit": 50,
    }, headers=H).json()
    firms = {x["company_domain"] for x in partners.get("results", []) if x.get("company_domain")}
    enriched = requests.post(f"{CD}/company/enrich", json={"domains": list(firms)}, headers=H).json()
    byfirm = {e["domain"]: e for e in enriched}
    ranked = []
    for x in partners.get("results", []):
        firm = byfirm.get(x.get("company_domain"), {})
        # stage fit: check portfolio
        fit = any(p.stage.lower() in (t or "").lower() for t in firm.get("investment_stages", []))
        ranked.append({"name": x["name"], "firm": firm.get("name"), "stage_fit": fit})
    ranked.sort(key=lambda r: r["stage_fit"], reverse=True)
    return {"matches": ranked[:20]}
