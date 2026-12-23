"""Pure-Python PDF (ReportLab) and Excel (openpyxl) export generators."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from typing import Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

UNIVERSITY_NAME = "Punjab Tianjin University of Technology (PTUT), Lahore"
NAVY = colors.HexColor("#1E3A8A")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER_COL = colors.HexColor("#CBD5E1")


def generate_fine_receipt_pdf(
    *,
    receipt_no: str,
    student_name: str,
    roll_number: str,
    department: str,
    section: str,
    fine_type: str,
    amount: str,
    calculation_detail: str,
    status: str,
    issued_at: str,
    paid_at: str,
    waive_reason: str,
    book_title: str = "N/A",
    accession_no: str = "N/A",
) -> bytes:
    """Generate a clean, printable A4 PTUT fine receipt PDF using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "PTUTTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=NAVY,
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "PTUTSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=SLATE,
        spaceAfter=10,
    )
    label_style = ParagraphStyle(
        "Label",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=SLATE,
    )
    val_style = ParagraphStyle(
        "Val",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=colors.HexColor("#0F172A"),
    )

    elements = [
        Paragraph(UNIVERSITY_NAME, title_style),
        Paragraph("Central Library — Official Fine Receipt", sub_style),
        Spacer(1, 6),
    ]

    meta_rows = [
        [Paragraph("Receipt No.", label_style), Paragraph(receipt_no, val_style),
         Paragraph("Status", label_style), Paragraph(status.upper(), val_style)],
        [Paragraph("Issued Date", label_style), Paragraph(issued_at, val_style),
         Paragraph("Payment Date", label_style), Paragraph(paid_at or "—", val_style)],
    ]
    meta_table = Table(meta_rows, colWidths=[30 * mm, 55 * mm, 30 * mm, 55 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COL),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_COL),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.extend([meta_table, Spacer(1, 12)])

    details_rows = [
        [Paragraph("Field", label_style), Paragraph("Details", label_style)],
        [Paragraph("Student Name", label_style), Paragraph(student_name, val_style)],
        [Paragraph("Roll Number", label_style), Paragraph(roll_number, val_style)],
        [Paragraph("Department & Section", label_style), Paragraph(f"{department} — Section {section}", val_style)],
        [Paragraph("Book Title", label_style), Paragraph(book_title, val_style)],
        [Paragraph("Accession No.", label_style), Paragraph(accession_no, val_style)],
        [Paragraph("Fine Type", label_style), Paragraph(fine_type.capitalize(), val_style)],
        [Paragraph("Calculation Breakdown", label_style), Paragraph(calculation_detail, val_style)],
        [Paragraph("Total Fine Amount", label_style), Paragraph(f"Rs. {amount}", title_style)],
    ]
    if waive_reason:
        details_rows.append([Paragraph("Waiver Reason", label_style), Paragraph(waive_reason, val_style)])

    details_table = Table(details_rows, colWidths=[52 * mm, 118 * mm])
    details_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COL),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_COL),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.extend([details_table, Spacer(1, 28)])

    sig_rows = [
        ["___________________________", "", "___________________________"],
        ["Student Signature", "", "Librarian / Cashier Signature"],
    ]
    sig_table = Table(sig_rows, colWidths=[65 * mm, 40 * mm, 65 * mm])
    sig_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (-1, -1), SLATE),
            ]
        )
    )
    elements.append(sig_table)
    elements.append(Spacer(1, 14))
    elements.append(
        Paragraph(
            f"Generated on {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')} — Keep this receipt for university clearance.",
            sub_style,
        )
    )

    doc.build(elements)
    return buffer.getvalue()


def generate_report_pdf(
    *,
    report_title: str,
    date_range_label: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    summary_line: str = "",
) -> bytes:
    """Generate a landscape A4 multi-column PDF report using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )
    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "RepHeading",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=NAVY,
        spaceAfter=2,
    )
    meta = ParagraphStyle(
        "RepMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=SLATE,
        spaceAfter=8,
    )
    cell_style = ParagraphStyle(
        "RepCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.8,
        leading=9.5,
        textColor=colors.HexColor("#0F172A"),
    )
    hdr_style = ParagraphStyle(
        "RepHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=colors.white,
    )

    elements = [
        Paragraph(f"{UNIVERSITY_NAME} — {report_title}", heading),
        Paragraph(
            f"Range: {date_range_label} | Records: {len(rows)} | Generated: "
            f"{datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')}",
            meta,
        ),
    ]

    if not rows:
        elements.append(Paragraph("No records match the selected report filters.", cell_style))
    else:
        available_width = landscape(A4)[0] - 24 * mm
        col_width = available_width / max(len(headers), 1)
        data = [[Paragraph(str(h), hdr_style) for h in headers]]
        for row in rows:
            data.append([Paragraph(str(cell), cell_style) for cell in row])

        table = Table(data, colWidths=[col_width] * len(headers), repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COL),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(table)

    if summary_line:
        elements.extend([Spacer(1, 8), Paragraph(f"<b>Summary:</b> {summary_line}", meta)])

    doc.build(elements)
    return buffer.getvalue()


def generate_report_excel(
    *,
    report_title: str,
    date_range_label: str,
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
    summary_line: str = "",
) -> bytes:
    """Generate a styled Excel (.xlsx) workbook using openpyxl."""
    wb = Workbook()
    ws = wb.active
    ws.title = report_title[:31] or "Report"

    navy_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    zebra_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    total_cols = max(len(headers), 1)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=total_cols)
    title_cell = ws.cell(row=1, column=1, value=f"{UNIVERSITY_NAME} — {report_title}")
    title_cell.font = Font(name="Calibri", size=13, bold=True, color="1E3A8A")
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=total_cols)
    meta_cell = ws.cell(
        row=2,
        column=1,
        value=f"Range: {date_range_label} | Records: {len(rows)} | Generated: {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')}",
    )
    meta_cell.font = Font(name="Calibri", size=10, color="475569")
    ws.row_dimensions[2].height = 18

    header_row = 4
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=str(header))
        cell.fill = navy_fill
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.border = border
    ws.row_dimensions[header_row].height = 20

    for row_offset, row in enumerate(rows, start=1):
        excel_row = header_row + row_offset
        for col_idx, raw_value in enumerate(row, start=1):
            value = float(raw_value) if isinstance(raw_value, Decimal) else raw_value
            cell = ws.cell(row=excel_row, column=col_idx, value=value)
            cell.font = Font(name="Calibri", size=10, color="0F172A")
            cell.border = border
            cell.alignment = Alignment(vertical="center")
            if row_offset % 2 == 0:
                cell.fill = zebra_fill

    if summary_line:
        summary_row = header_row + len(rows) + 2
        ws.merge_cells(start_row=summary_row, start_column=1, end_row=summary_row, end_column=total_cols)
        sc = ws.cell(row=summary_row, column=1, value=f"Summary: {summary_line}")
        sc.font = Font(name="Calibri", size=10, bold=True, color="1E3A8A")

    ws.freeze_panes = f"A{header_row + 1}"

    for col_idx, header in enumerate(headers, start=1):
        max_len = len(str(header))
        for row in rows:
            if col_idx - 1 < len(row):
                max_len = max(max_len, len(str(row[col_idx - 1])))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 3, 12), 42)

    output = BytesIO()
    wb.save(output)
    return output.getvalue()
