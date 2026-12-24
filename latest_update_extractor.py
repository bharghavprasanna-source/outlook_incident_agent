import json
import os

INPUT_FILE = "data/grouped_incidents.json"
OUTPUT_FILE = "data/latest_incident_updates.json"

def extract_and_save_latest_updates(grouped_incidents=None):
    if not grouped_incidents and os.path.exists(INPUT_FILE):
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            grouped_incidents = json.load(f).get("grouped_incidents", [])

    processed_incidents = []

    for group in grouped_incidents:
        emails = group.get("emails", [])
        if not emails:
            continue

        # Sort emails chronologically by received time if available
        sorted_emails = sorted(emails, key=lambda x: x.get("receivedDateTime", ""))
        
        # Latest email provides the primary status and metadata
        latest_email = sorted_emails[-1]
        
        # Compile content from ALL emails for this incident
        all_email_contents = []
        for idx, em in enumerate(sorted_emails, start=1):
            subj = em.get("subject", "No Subject")
            time_recv = em.get("receivedDateTime_IST", "Unknown Time")
            body = em.get("originalHTML", em.get("content", ""))
            all_email_contents.append(f"--- Email {idx} ({time_recv}) --- \nSubject: {subj}\n{body}\n")

        combined_full_history = "\n".join(all_email_contents)

        processed_incidents.append({
            "incident_number": group.get("incident_number"),
            "priority": group.get("priority", "P2"),
            "category": group.get("category", "N/A"),
            "total_emails": len(emails),
            "latest_update": latest_email,
            "full_incident_history": combined_full_history
        })

    os.makedirs("data", exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump({"incidents": processed_incidents}, f, indent=4, ensure_ascii=False)

    print(f"Total incidents processed with full history: {len(processed_incidents)}")
    print(f"Output saved to: {OUTPUT_FILE}")
    return processed_incidents

if __name__ == "__main__":
    extract_and_save_latest_updates()