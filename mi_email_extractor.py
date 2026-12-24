import json
import re
from bs4 import BeautifulSoup
from ollama_summarizer import summarize_incident

def parse_mi_html_content(subject, html_body):
    soup = BeautifulSoup(html_body, "html.parser")
    
    for element in soup.find_all(["script", "style", "img", "head"]):
        element.decompose()

    text = soup.get_text(separator="\n", strip=True)
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]

    inc_match = re.search(r"(INC\d+)", subject, re.IGNORECASE)
    priority_match = re.search(r"(P\d+)", subject, re.IGNORECASE)
    status_match = re.search(r"\b(NEW|UPDATE|RESOLVED)\b", subject, re.IGNORECASE)

    incident_number = inc_match.group(1).upper() if inc_match else "UNKNOWN"
    priority = priority_match.group(1).upper() if priority_match else "P2"
    
    status = "In-Progress"
    status_color = "#D9822B" # Orange
    
    if status_match and status_match.group(1).upper() == "RESOLVED":
        status = "Resolved"
        status_color = "#246B35" # Green
    else:
        for i, line in enumerate(lines):
            if line.lower() == "issue resolved on" and i + 1 < len(lines):
                res_val = lines[i + 1].strip().upper()
                if res_val and res_val != "NA":
                    status = "Resolved"
                    status_color = "#246B35"

    fields = {
        "Impacted Service/Service Offering": "N/A",
        "MI Reported On": "N/A",
        "Issue Resolved On": "N/A",
        "Impact(s)": "No summary provided."
    }

    for i, line in enumerate(lines):
        for key in fields.keys():
            if line.lower() == key.lower() and i + 1 < len(lines):
                fields[key] = lines[i + 1]

    raw_service = fields.get("Impacted Service/Service Offering", "N/A")
    service_prefix = raw_service.split("/")[0].strip() if "/" in raw_service else raw_service

    impacted_unit_service = (
        f"{service_prefix}<br>"
        f"<b>Status:</b> <span style=\"color:{status_color}; font-weight:bold;\">{status}</span>"
    )
    
    impacting_unit_service = ""

    date_time_str = (
        f"{incident_number}<br><br>"
        f"<b>Start Date & Time:</b><br>"
        f"{fields.get('MI Reported On', 'N/A')}<br><br>"
        f"<b>End Date & Time:</b><br>"
        f"{fields.get('Issue Resolved On', 'N/A')}"
    )

    raw_summary = fields.get("Impact(s)", "No summary provided.")
    
    # Send raw summary text to local Ollama instance for professional refinement
    incident_summary = summarize_incident(raw_summary)

    return {
        "incident_number": incident_number,
        "priority": priority,
        "status": status,
        "impacted_unit_service": impacted_unit_service,
        "impacting_unit_service": impacting_unit_service,
        "date_time": date_time_str,
        "incident_summary": incident_summary
    }

if __name__ == "__main__":
    print("MI Email Extractor with Ollama ready.")