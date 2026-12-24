# Outlook Incident Agent

A Python automation tool that fetches Major Incident (MI) emails from Outlook via the Microsoft Graph API, groups multi-email incident threads, generates formatted Excel and HTML summary reports, uploads outputs to OneDrive, and summarizes updates locally using **Qwen** in **LM Studio**.

## Key Features
- **Automated Email Ingestion:** Connects to Microsoft Graph using Microsoft Entra authentication (`auth.py`) with configurable lookback windows (24-hour weekday cycles and 72-hour Friday-to-Monday windows in IST).
- **Parsing & Grouping:** Extracts impacted services, strips raw HTML tags, and consolidates multiple email updates per incident.
- **Formatted Reporting:** Generates `output/Daily_MI_Summary.xlsx` with bold headers and color-coded statuses (`Resolved` in green, `In-Progress` in orange), alongside HTML report generation and OneDrive upload support.
- **Local AI Summarization:** Runs incident summarization locally via a **Qwen** model served through **LM Studio**, keeping incident data off external public APIs.

> **Setup:** For complete step-by-step installation, Microsoft Entra configuration, and LM Studio setup instructions, see `STEP_BY_STEP_GUIDE.txt`.