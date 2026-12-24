from auth import get_access_token
from fetch_emails import fetch_and_process_emails
from incident_parser import parse_and_save_incidents
from incident_grouper import group_and_save_incidents
from latest_update_extractor import extract_and_save_latest_updates
from mi_email_extractor import parse_mi_html_content
from excel_generator import generate_excel_report
from report_template_sender import (
    upload_excel_to_onedrive,
    generate_html_report,
    save_html_report,
    send_report
)

def main():


    # Step 1: Centralized Authentication
    print("\n[Step 1/7] Authenticating with Microsoft...")
    access_token = get_access_token()

    # Step 2: Fetch emails from the collection window
    print("\n[Step 2/7] Fetching Outlook emails...")
    cleaned_emails = fetch_and_process_emails(access_token)

    if not cleaned_emails:
        print("\nNo emails found in the collection window. Exiting process.")
        return

    # Step 3: Parse valid MI emails
    print("\n[Step 3/7] Parsing valid Major Incident subjects...")
    parsed_emails = parse_and_save_incidents(cleaned_emails)

    if not parsed_emails:
        print("\nNo valid Major Incident emails found after parsing. Exiting process.")
        return

    # Step 4: Group emails by incident number
    print("\n[Step 4/7] Grouping emails by incident number...")
    grouped_incidents = group_and_save_incidents(parsed_emails)

    # Step 5: Extract latest updates & structured HTML details
    print("\n[Step 5/7] Extracting latest updates and structured HTML details...")
    latest_updates = extract_and_save_latest_updates(grouped_incidents)

    formatted_incidents = []
    for item in latest_updates:
        latest = item.get("latest_update", {})
        full_history = item.get("full_incident_history", latest.get("originalHTML", ""))
        subject = latest.get("subject", "")

        # Extract structured details using latest email, but summarize across full multi-email history
        extracted_mi = parse_mi_html_content(subject, full_history)

        formatted_incidents.append({
            "priority": extracted_mi.get("priority", item.get("priority", "P2")),
            "impacted_unit_service": extracted_mi.get("impacted_unit_service", ""),
            "impacting_unit_service": "",
            "date_time": extracted_mi.get("date_time", f"Incident: {item.get('incident_number')}"),
            "incident_summary": extracted_mi.get("incident_summary", "No summary provided.")
        })

    # Step 6: Generate Excel report & Upload to OneDrive
    print("\n[Step 6/7] Generating Excel report and uploading to OneDrive...")
    generate_excel_report(formatted_incidents)
    excel_link = upload_excel_to_onedrive(access_token)

    # Step 7: Generate HTML report and send via Outlook
    print("\n[Step 7/7] Generating HTML report and sending via Outlook...")
    html_content = generate_html_report(formatted_incidents, excel_link)
    save_html_report(html_content)
    send_report(access_token, html_content)

    print("\n==================================================")
    print("       PIPELINE COMPLETED SUCCESSFULLY!           ")
    print("==================================================")

if __name__ == "__main__":
    main()