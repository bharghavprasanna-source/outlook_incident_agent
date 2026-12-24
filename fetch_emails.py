import os
import json
import requests

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from html import unescape
from html.parser import HTMLParser

from auth import get_access_token


# =========================================================
# 1. CONFIGURATION
# =========================================================

GRAPH_URL = "https://graph.microsoft.com/v1.0"
IST = ZoneInfo("Asia/Kolkata")


# =========================================================
# 2. HTML EMAIL BODY EXTRACTOR
# =========================================================

class EmailHTMLParser(HTMLParser):

    BLOCK_TAGS = {
        "p", "div", "br", "tr", "table",
        "li", "h1", "h2", "h3", "h4",
        "section", "article"
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text_parts = []
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)

        if tag in self.BLOCK_TAGS:
            self.add_separator()

        if tag == "a":
            href = attributes.get("href")
            if href:
                self.links.append(href)

        if tag == "img":
            self.images.append({
                "src": attributes.get("src", ""),
                "alt": attributes.get("alt", "")
            })

    def handle_endtag(self, tag):
        if tag in self.BLOCK_TAGS:
            self.add_separator()

    def handle_data(self, data):
        text = " ".join(data.split())
        if text:
            self.text_parts.append(text)

    def add_separator(self):
        if self.text_parts and self.text_parts[-1] != "\n":
            self.text_parts.append("\n")

    def get_text(self):
        text = "".join(self.text_parts)
        lines = [line.strip() for line in text.splitlines()]
        return "\n".join(line for line in lines if line)


def extract_body_details(body):
    if not body:
        return "", "", [], []

    content = body.get("content", "")
    content_type = body.get("contentType", "").lower()

    if content_type == "html":
        parser = EmailHTMLParser()
        parser.feed(content)
        readable_text = unescape(parser.get_text())
        return readable_text, content, parser.links, parser.images

    return content, "", [], []


# =========================================================
# 3. MAIN FETCH & PROCESS FUNCTION
# =========================================================

def fetch_and_process_emails(access_token=None):
    """
    Retrieves emails using the centralized access token.
    Extends the lookback window to 72 hours if today is Monday to cover the weekend.
    """
    if not access_token:
        access_token = get_access_token()

    now_utc = datetime.now(timezone.utc)
    
    # Monday check: If Monday (weekday() == 0), look back 72 hours (3 days) to cover the weekend.
    hours_to_look_back = 72 if now_utc.weekday() == 0 else 24
    
    start_time = now_utc - timedelta(hours=hours_to_look_back)
    start_time_string = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")

    print("\n========================================")
    print(f"          COLLECTION TIME RANGE ({hours_to_look_back} HOURS)")
    print("========================================")
    print("From (IST):", start_time.astimezone(IST).strftime("%d-%m-%Y %I:%M:%S %p"))
    print("To   (IST):", now_utc.astimezone(IST).strftime("%d-%m-%Y %I:%M:%S %p"))

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Prefer": 'outlook.body-content-type="html"'
    }

    url = f"{GRAPH_URL}/me/messages"
    params = {
        "$filter": f"receivedDateTime ge {start_time_string}",
        "$orderby": "receivedDateTime desc",
        "$select": (
            "id,"
            "internetMessageId,"
            "parentFolderId,"
            "subject,"
            "receivedDateTime,"
            "from,"
            "toRecipients,"
            "ccRecipients,"
            "body"
        ),
        "$top": 100
    }

    all_emails = []
    page_number = 1

    print("\nCollecting emails...")

    while url:
        print(f"Retrieving page {page_number}...")

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=60
        )

        if response.status_code != 200:
            print("\nMicrosoft Graph error:")
            print("Status:", response.status_code)
            print(response.text)
            raise SystemExit(1)

        data = response.json()
        emails = data.get("value", [])
        all_emails.extend(emails)

        print("Emails received on this page:", len(emails))

        url = data.get("@odata.nextLink")
        params = None
        page_number += 1

    print("\nTotal raw emails retrieved:", len(all_emails))

    os.makedirs("data", exist_ok=True)
    raw_file = "data/outlook_emails_last_24h_raw.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(all_emails, file, indent=4, ensure_ascii=False)

    formatted_emails = []

    for email in all_emails:
        received_utc = datetime.fromisoformat(
            email["receivedDateTime"].replace("Z", "+00:00")
        )
        received_ist = received_utc.astimezone(IST)

        sender_details = (
            email.get("from", {})
            .get("emailAddress", {})
        )

        recipients = []
        for recipient in email.get("toRecipients", []):
            address = recipient.get("emailAddress", {})
            recipients.append({
                "name": address.get("name", ""),
                "email": address.get("address", "")
            })

        cc_recipients = []
        for recipient in email.get("ccRecipients", []):
            address = recipient.get("emailAddress", {})
            cc_recipients.append({
                "name": address.get("name", ""),
                "email": address.get("address", "")
            })

        original_body = email.get("body", {})
        body_text, original_html, links, images = extract_body_details(original_body)

        formatted_email = {
            "id": email.get("id"),
            "internetMessageId": email.get("internetMessageId"),
            "parentFolderId": email.get("parentFolderId"),
            "subject": email.get("subject", ""),
            "sender": {
                "name": sender_details.get("name", ""),
                "email": sender_details.get("address", "")
            },
            "recipients": recipients,
            "ccRecipients": cc_recipients,
            "receivedDateTime_UTC": received_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "receivedDateTime_IST": received_ist.strftime("%d-%m-%Y %I:%M:%S %p IST"),
            "receivedDateTime_ISO": received_utc.isoformat(),
            "bodyContentType": original_body.get("contentType", ""),
            "body": body_text,
            "originalHTML": original_html,
            "links": links,
            "images": images
        }
        formatted_emails.append(formatted_email)

    unique_emails = {}
    duplicate_emails = []

    for email in formatted_emails:
        message_id = email.get("internetMessageId") or email.get("id")

        if message_id not in unique_emails:
            unique_emails[message_id] = email
        else:
            duplicate_emails.append({
                "internetMessageId": message_id,
                "subject": email.get("subject"),
                "duplicate_id": email.get("id"),
                "original_id": unique_emails[message_id].get("id"),
                "duplicate_folder_id": email.get("parentFolderId"),
                "original_folder_id": unique_emails[message_id].get("parentFolderId"),
                "duplicate_received_IST": email.get("receivedDateTime_IST")
            })

    cleaned_emails = list(unique_emails.values())
    cleaned_emails.sort(key=lambda x: x["receivedDateTime_ISO"], reverse=True)

    cleaned_file = "data/outlook_emails_last_24h_cleaned.json"
    with open(cleaned_file, "w", encoding="utf-8") as file:
        json.dump(cleaned_emails, file, indent=4, ensure_ascii=False)

    duplicate_file = "data/duplicate_emails_report.json"
    with open(duplicate_file, "w", encoding="utf-8") as file:
        json.dump(duplicate_emails, file, indent=4, ensure_ascii=False)

    print("\n========================================")
    print("       OUTLOOK COLLECTION REPORT")
    print("========================================")
    print("Raw emails retrieved:", len(all_emails))
    print("Unique emails retained:", len(cleaned_emails))
    print("Duplicate copies detected:", len(duplicate_emails))

    return cleaned_emails


if __name__ == "__main__":
    token = get_access_token()
    fetch_and_process_emails(token)