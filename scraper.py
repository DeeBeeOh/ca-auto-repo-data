import json
import re
from io import BytesIO
import requests
from pypdf import PdfReader

DATA_FILE = "repo-data.json"

CANDIDATES = [
    {"quarter": "Q4 2026", "date": "2026-12-31", "urls": [
        "https://www.transunion.ca/content/dam/transunion/ca/business/collateral/report/canada-q4-26-ciir-report.pdf",
        "https://media.transunion.com/content/dam/transunion/ca/business/collateral/report/canada-q4-26-ciir-report.pdf"
    ]},
    {"quarter": "Q1 2027", "date": "2027-03-31", "urls": [
        "https://www.transunion.ca/content/dam/transunion/ca/business/collateral/report/canada-q1-27-ciir-report.pdf",
        "https://media.transunion.com/content/dam/transunion/ca/business/collateral/report/canada-q1-27-ciir-report.pdf"
    ]},
    {"quarter": "Q2 2027", "date": "2027-06-30", "urls": [
        "https://www.transunion.ca/content/dam/transunion/ca/business/collateral/report/canada-q2-27-ciir-report.pdf",
        "https://media.transunion.com/content/dam/transunion/ca/business/collateral/report/canada-q2-27-ciir-report.pdf"
    ]},
    {"quarter": "Q3 2027", "date": "2027-09-30", "urls": [
        "https://www.transunion.ca/content/dam/transunion/ca/business/collateral/report/canada-q3-27-ciir-report.pdf",
        "https://media.transunion.com/content/dam/transunion/ca/business/collateral/report/canada-q3-27-ciir-report.pdf"
    ]}
]

def extract_auto_60dpd(pdf_bytes):
    reader = PdfReader(BytesIO(pdf_bytes))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    auto_section = re.search(r"Auto\s+Loan.*?(?=Mortgage|Installment|Credit Card|$)", full_text, re.DOTALL | re.IGNORECASE)
    if not auto_section:
        return None
    match = re.search(r"Account Delinquency Rate\s*\(60\+\s*DPD\)\s*([0-9]+\.[0-9]+)%", auto_section.group(0))
    return float(match.group(1)) if match else None

def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        records = json.load(f)

    existing_dates = {row["date"] for row in records}
    updated = False

    for item in CANDIDATES:
        if item["date"] in existing_dates:
            continue
        for url in item["urls"]:
            try:
                resp = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
                if resp.status_code == 200 and resp.headers.get("Content-Type", "").startswith("application/pdf"):
                    rate = extract_auto_60dpd(resp.content)
                    if rate is not None:
                        records.append({
                            "date": item["date"],
                            "value": rate,
                            "label": item["quarter"]
                        })
                        existing_dates.add(item["date"])
                        updated = True
                        print(f"Added {item['quarter']}: {rate}%")
                        break
            except Exception as e:
                print(f"Checked {url}: {e}")

    if updated:
        records.sort(key=lambda x: x["date"])
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)
    else:
        print("No new quarterly report found yet.")

if __name__ == "__main__":
    main()
