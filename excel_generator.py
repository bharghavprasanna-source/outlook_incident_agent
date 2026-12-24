from pathlib import Path
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
import re

def clean_html_for_excel(text):
    if not text:
        return ""
    # Replace HTML line breaks with actual newlines for Excel
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    # Strip remaining HTML tags (like <b>, <span>, etc.)
    text = re.sub(r"<.*?>", "", text)
    return text.strip()
# ============================================================
# 1. CONFIGURATION
# ============================================================

OUTPUT_FILE = Path("output/Daily_MI_Summary.xlsx")

HEADERS = [
    "Priority",
    "Impacted Solution Unit and Impacted Service",
    "Impacting Solution Unit and Impacting Service",
    "Date and Time (EET)",
    "Incident Summary"
]

# ============================================================
# 2. PRIORITY SORTING
# ============================================================

def priority_sort_key(incident):
    priority = str(incident.get("priority", "")).upper()
    if priority.startswith("P") and priority[1:].isdigit():
        return int(priority[1:])
    return 999

def sort_incidents(incidents):
    return sorted(incidents, key=priority_sort_key)

# ============================================================
# 3. CREATE WORKBOOK
# ============================================================

def generate_excel_report(incidents):
    incidents = sort_incidents(incidents)
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Daily MI Summary"
    worksheet.sheet_view.showGridLines = False

    # Title
    worksheet.merge_cells("A1:E1")
    title_cell = worksheet["A1"]
    title_cell.value = "DAILY MAJOR INCIDENT SUMMARY"
    title_cell.font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(fill_type="solid", fgColor="4472C4")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    worksheet.row_dimensions[1].height = 32

    # Report date
    worksheet.merge_cells("A2:E2")
    date_cell = worksheet["A2"]
    date_cell.value = "Generated on: " + datetime.now().strftime("%d %B %Y")
    date_cell.font = Font(name="Calibri", size=11, italic=True, color="666666")
    date_cell.alignment = Alignment(horizontal="right")

    # Table Headers
    header_row = 4
    thin_grey = Side(style="thin", color="A3A3A3")
    cell_border = Border(left=thin_grey, right=thin_grey, top=thin_grey, bottom=thin_grey)

    for column, header in enumerate(HEADERS, start=1):
        cell = worksheet.cell(row=header_row, column=column, value=header)
        cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        cell.fill = PatternFill(fill_type="solid", fgColor="4472C4")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = cell_border

    worksheet.row_dimensions[header_row].height = 48

    # Incident Rows
    for row_number, incident in enumerate(incidents, start=header_row + 1):
        values = [
            clean_html_for_excel(incident.get("priority", "")),
            clean_html_for_excel(incident.get("impacted_unit_service", "")),
            clean_html_for_excel(incident.get("impacting_unit_service", "")),
            clean_html_for_excel(incident.get("date_time", "")),
            clean_html_for_excel(incident.get("incident_summary", ""))
        ]

        for column, value in enumerate(values, start=1):
            cell = worksheet.cell(row=row_number, column=column, value=value)
            cell.font = Font(name="Calibri", size=11, color="000000")
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            cell.border = cell_border

            if row_number % 2 == 1:
                cell.fill = PatternFill("solid", fgColor="DDEBF7")

        worksheet.row_dimensions[row_number].height = 115

    # Column widths
    column_widths = {"A": 12, "B": 32, "C": 32, "D": 30, "E": 65}
    for column, width in column_widths.items():
        worksheet.column_dimensions[column].width = width

    worksheet.freeze_panes = "A5"
    last_row = header_row + max(len(incidents), 1)
    worksheet.auto_filter.ref = f"A4:E{last_row}"

    # Print setup
    worksheet.page_setup.orientation = "landscape"
    worksheet.page_setup.paperSize = worksheet.PAPERSIZE_A4
    worksheet.page_setup.fitToWidth = 1
    worksheet.page_setup.fitToHeight = 0
    worksheet.sheet_properties.pageSetUpPr.fitToPage = True

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT_FILE)
    print("Excel report successfully generated at:", OUTPUT_FILE)
    return OUTPUT_FILE