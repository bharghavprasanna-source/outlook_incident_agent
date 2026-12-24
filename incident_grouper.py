import json
import os
from collections import defaultdict
from datetime import datetime

# =========================================================
# 1. FILE CONFIGURATION
# =========================================================

INPUT_FILE = "data/parsed_incidents.json"
OUTPUT_FILE = "data/grouped_incidents.json"

# =========================================================
# 2. LOAD PARSED INCIDENT EMAILS
# =========================================================

def load_parsed_emails():
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(
            "Parsed incident file not found. "
            "Run incident_parser.py first."
        )
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data.get("parsed_emails", [])

# =========================================================
# 3. CONVERT EMAIL TIME TO DATETIME
# =========================================================

def get_received_time(email):
    received_time = email.get("receivedDateTime_UTC")
    if not received_time:
        return datetime.min
    return datetime.strptime(received_time, "%Y-%m-%d %H:%M:%S UTC")

# =========================================================
# 4. GROUP EMAILS BY INCIDENT NUMBER
# =========================================================

def group_incidents(emails=None):
    if emails is None:
        emails = load_parsed_emails()

    incident_groups = defaultdict(list)

    for email in emails:
        incident_number = email.get("incident_number")
        if not incident_number:
            continue
        incident_groups[incident_number].append(email)

    grouped_incidents = []

    for incident_number, incident_emails in incident_groups.items():
        incident_emails.sort(key=get_received_time)
        latest_email = incident_emails[-1]

        grouped_incident = {
            "incident_number": incident_number,
            "category": latest_email.get("category"),
            "priority": latest_email.get("priority"),
            "latest_status": latest_email.get("status"),
            "total_emails": len(incident_emails),
            "first_received": incident_emails[0].get("receivedDateTime_UTC"),
            "last_updated": latest_email.get("receivedDateTime_UTC"),
            "status_history": [
                {
                    "status": email.get("status"),
                    "received": email.get("receivedDateTime_UTC"),
                    "subject": email.get("subject")
                }
                for email in incident_emails
            ],
            "emails": incident_emails
        }
        grouped_incidents.append(grouped_incident)

    grouped_incidents.sort(key=lambda x: x["last_updated"], reverse=True)
    return grouped_incidents

# =========================================================
# 5. SAVE GROUPED INCIDENTS
# =========================================================

def save_grouped_incidents(grouped_incidents):
    output_data = {
        "total_incidents": len(grouped_incidents),
        "total_incident_emails": sum(
            incident["total_emails"] for incident in grouped_incidents
        ),
        "incidents": grouped_incidents
    }

    os.makedirs("data", exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output_data, file, indent=4, ensure_ascii=False)

    return output_data

# =========================================================
# 6. MAIN PIPELINE FUNCTION
# =========================================================

def group_and_save_incidents(emails=None):
    print("\nGrouping emails by INC number...")
    grouped_list = group_incidents(emails)
    output_data = save_grouped_incidents(grouped_list)
    print("Total unique incidents:", output_data["total_incidents"])
    print("Grouped data saved to:", OUTPUT_FILE)
    return grouped_list


if __name__ == "__main__":
    emails = load_parsed_emails()
    group_and_save_incidents(emails)