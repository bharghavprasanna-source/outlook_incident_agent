import json
import os
import re

INPUT_FILE = "data/outlook_emails_last_24h_cleaned.json"
OUTPUT_FILE = "data/parsed_incidents.json"

os.makedirs("data", exist_ok=True)

def parse_subject(subject):
    subject = subject.strip()
    
    # Look for INC number
    inc_match = re.search(r"(INC\d+)", subject, re.IGNORECASE)
    # Look for Priority (P1, P2, etc.)
    priority_match = re.search(r"(P\d+)", subject, re.IGNORECASE)
    
    if inc_match and priority_match:
        # Determine status from subject prefix
        status = "NEW"
        if "update" in subject.lower():
            status = "UPDATE"
        elif "resolve" in subject.lower():
            status = "RESOLVED"

        return {
            "is_valid": True,
            "error": None,
            "status": status,
            "category": "Major Incident",
            "priority": priority_match.group(1).upper(),
            "incident_number": inc_match.group(1).upper()
        }

    return {
        "is_valid": False,
        "error": f"Subject does not contain INC or Priority: '{subject}'",
        "status": None,
        "category": None,
        "priority": None,
        "incident_number": None
    }

def load_emails():
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

def parse_emails(emails=None):
    if emails is None:
        emails = load_emails()

    parsed_emails = []
    invalid_emails = []

    for email in emails:
        subject = email.get("subject", "")
        parsed_data = parse_subject(subject)

        parsed_email = {
            "email_id": email.get("id"),
            "internetMessageId": email.get("internetMessageId"),
            "subject": subject,
            "sender": email.get("sender", {}),
            "receivedDateTime_UTC": email.get("receivedDateTime_UTC"),
            "receivedDateTime_IST": email.get("receivedDateTime_IST"),
            "body": email.get("body", ""),
            "originalHTML": email.get("originalHTML", ""),
            "links": email.get("links", []),
            "images": email.get("images", []),
            "is_valid": parsed_data["is_valid"],
            "parse_error": parsed_data["error"],
            "status": parsed_data["status"],
            "category": parsed_data["category"],
            "priority": parsed_data["priority"],
            "incident_number": parsed_data["incident_number"]
        }

        if parsed_data["is_valid"]:
            parsed_emails.append(parsed_email)
        else:
            invalid_emails.append(parsed_email)

    return parsed_emails, invalid_emails

def save_results(parsed_emails, invalid_emails):
    output_data = {
        "total_emails_processed": len(parsed_emails) + len(invalid_emails),
        "valid_incident_emails": len(parsed_emails),
        "invalid_emails": len(invalid_emails),
        "parsed_emails": parsed_emails,
        "invalid_emails_data": invalid_emails
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output_data, file, indent=4, ensure_ascii=False)
    return output_data

def parse_and_save_incidents(emails=None):
    print("\nParsing incident subjects...")
    parsed_emails, invalid_emails = parse_emails(emails)
    output_data = save_results(parsed_emails, invalid_emails)
    print("Total emails processed:", output_data["total_emails_processed"])
    print("Valid incident emails:", output_data["valid_incident_emails"])
    print("Invalid emails:", output_data["invalid_emails"])
    return parsed_emails

if __name__ == "__main__":
    emails = load_emails()
    parse_and_save_incidents(emails)