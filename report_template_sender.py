import html
from datetime import datetime
from pathlib import Path
import requests

from auth import get_access_token

# ============================================================
# 1. CONFIGURATION
# ============================================================

GRAPH_URL = "https://graph.microsoft.com/v1.0"
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", "recipient@example.com")
HTML_OUTPUT_FILE = Path("output/daily_mi_summary_test.html")
EXCEL_OUTPUT_FILE = Path("output/Daily_MI_Summary.xlsx")
ONEDRIVE_FILENAME = "Daily_MI_Summary_Test.xlsx"

# ============================================================
# 2. HTML FORMATTING
# ============================================================

def format_cell(value):
    safe_value = html.escape(str(value or ""))
    return safe_value.replace("\n", "<br>")

def generate_html_report(incidents, excel_link):
    rows = ""
    for incident in incidents:
        prio = incident.get("priority", "")
        unit = incident.get("impacted_unit_service", "")
        impacting = incident.get("impacting_unit_service", "")
        dt = incident.get("date_time", "")
        summary = incident.get("incident_summary", "")

        rows += f"""
        <tr>
            <td style="border:1px solid #A3A3A3;padding:10px;vertical-align:top;font-weight:bold;white-space:nowrap;">
                {prio}
            </td>
            <td style="border:1px solid #A3A3A3;padding:10px;vertical-align:top;">
                {unit}
            </td>
            <td style="border:1px solid #A3A3A3;padding:10px;vertical-align:top;">
                {impacting}
            </td>
            <td style="border:1px solid #A3A3A3;padding:10px;vertical-align:top;">
                {dt}
            </td>
            <td style="border:1px solid #A3A3A3;padding:10px;vertical-align:top;">
                {summary}
            </td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="5" style="padding:15px;text-align:center;">No Major Incidents found.</td></tr>'

    report_date = datetime.now().strftime("%d %b %Y")
    safe_excel_link = html.escape(excel_link, quote=True)

    document = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Major Incident Summary</title>
    </head>
    <body style="margin:20px;font-family:Calibri,Arial,sans-serif;font-size:14px;color:#222222;">
        <p>Hello All,</p>
        <p>Please find the Major Incident Summary below:</p>
        <table cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;table-layout:fixed;font-family:Calibri,Arial,sans-serif;font-size:13px;">
            <thead>
                <tr style="background-color:#4472C4;color:#ffffff;font-weight:bold;">
                    <th style="width:7%;border:1px solid #A3A3A3;padding:9px;text-align:left;">Priority</th>
                    <th style="width:20%;border:1px solid #A3A3A3;padding:9px;text-align:left;">Impacted Solution Unit and Impacted Service</th>
                    <th style="width:20%;border:1px solid #A3A3A3;padding:9px;text-align:left;">Impacting Solution Unit and Impacting Service</th>
                    <th style="width:20%;border:1px solid #A3A3A3;padding:9px;text-align:left;">Date and Time (EET)</th>
                    <th style="width:33%;border:1px solid #A3A3A3;padding:9px;text-align:left;">Incident Summary</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br>
        <div style="border-top:1px solid #D9D9D9;padding-top:12px;">
            <p style="font-weight:bold;">Editable Excel Report</p>
            <p>To view or edit the report in Excel, use the link below:</p>
            <p><a href="{safe_excel_link}" style="color:#0563C1;font-weight:bold;">Open and Edit Daily MI Summary</a></p>
        </div>
        <br>
        <p>Best regards,<br>Major Incident Reporting System</p>
        <p style="font-size:11px;color:#777777;">Generated on {report_date}</p>
    </body>
    </html>
    """
    return document

def save_html_report(html_content):
    HTML_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUTPUT_FILE.write_text(html_content, encoding="utf-8")

# ============================================================
# 3. ONEDRIVE UPLOAD & SHARING LINK
# ============================================================

def upload_excel_to_onedrive(access_token=None):
    if not access_token:
        access_token = get_access_token()

    if not EXCEL_OUTPUT_FILE.exists():
        raise FileNotFoundError("Excel workbook was not found.")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    }

    upload_url = f"{GRAPH_URL}/me/drive/root:/{ONEDRIVE_FILENAME}:/content"

    with open(EXCEL_OUTPUT_FILE, "rb") as excel_file:
        response = requests.put(upload_url, headers=headers, data=excel_file, timeout=120)

    if response.status_code not in (200, 201):
        if response.status_code == 423:
            raise RuntimeError(
                "OneDrive upload failed (423 Locked): The file is currently open in Excel or locked by OneDrive. "
                "Please close the Excel file and run the script again."
            )
        raise RuntimeError(f"OneDrive upload failed: {response.status_code} - {response.text}")

    file_data = response.json()
    item_id = file_data.get("id")

    create_link_url = f"{GRAPH_URL}/me/drive/items/{item_id}/createLink"
    link_payload = {"type": "edit", "scope": "anonymous"}

    link_response = requests.post(
        create_link_url,
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
        json=link_payload,
        timeout=60
    )

    if link_response.status_code not in (200, 201):
        # If link already exists, try fetching existing permissions or item info
        item_url = f"{GRAPH_URL}/me/drive/items/{item_id}"
        item_resp = requests.get(item_url, headers={"Authorization": f"Bearer {access_token}"})
        if item_resp.status_code == 200:
            web_url = item_resp.json().get("webUrl")
            if web_url:
                return web_url

        raise RuntimeError(f"Could not create editing link: {link_response.status_code} - {link_response.text}")

    sharing_link = link_response.json().get("link", {}).get("webUrl")
    return sharing_link

# ============================================================
# 4. SEND OUTLOOK EMAIL
# ============================================================

def send_report(access_token, html_content):
    if not access_token:
        access_token = get_access_token()

    current_date = datetime.now().strftime("%d %b %Y")
    payload = {
        "message": {
            "subject": f"Major Incident Summary - {current_date}",
            "body": {"contentType": "HTML", "content": html_content},
            "toRecipients": [{"emailAddress": {"address": RECIPIENT_EMAIL}}]
        },
        "saveToSentItems": True
    }

    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    response = requests.post(f"{GRAPH_URL}/me/sendMail", headers=headers, json=payload, timeout=60)

    if response.status_code != 202:
        raise RuntimeError(f"Email sending failed: {response.status_code} - {response.text}")
    print("Outlook accepted the report for sending.")