import { jsPDF } from 'jspdf';
import autoTable from 'jspdf-autotable';
import * as XLSX from 'xlsx';
import { UNIVERSITY_CITY, UNIVERSITY_NAME, formatDate, formatRs } from '../data/constants';
import type { Fine, Student } from '../types/library';

export function downloadFineReceiptPdf(params: {
  fine: Fine;
  student?: Student;
  bookTitle?: string;
  accessionNo?: string;
}): void {
  const { fine, student, bookTitle = 'N/A', accessionNo = 'N/A' } = params;
  const doc = new jsPDF({ unit: 'mm', format: 'a4' });

  doc.setFont('helvetica', 'bold');
  doc.setFontSize(16);
  doc.setTextColor(30, 58, 138);
  doc.text(UNIVERSITY_NAME, 18, 22);

  doc.setFont('helvetica', 'normal');
  doc.setFontSize(10);
  doc.setTextColor(71, 85, 105);
  doc.text(`${UNIVERSITY_CITY} — Central Library Official Fine Receipt`, 18, 28);

  autoTable(doc, {
    startY: 36,
    theme: 'grid',
    styles: { fontSize: 9.5, cellPadding: 3.5 },
    body: [
      ['Receipt No.', fine.receiptNo, 'Status', fine.status.toUpperCase()],
      ['Issued Date', formatDate(fine.issuedAt), 'Payment Date', fine.paidAt ? formatDate(fine.paidAt) : '—'],
    ],
    columnStyles: {
      0: { fontStyle: 'bold', fillColor: [241, 245, 249], cellWidth: 32 },
      2: { fontStyle: 'bold', fillColor: [241, 245, 249], cellWidth: 32 },
    },
  });

  const bodyRows: Array<[string, string]> = [
    ['Student Name', student?.fullName ?? 'Unknown'],
    ['Roll Number', student?.rollNumber ?? '—'],
    ['Department & Section', student ? `${student.department} — Sec ${student.section}` : '—'],
    ['Book Title', bookTitle],
    ['Accession No.', accessionNo],
    ['Fine Type', fine.fineType.toUpperCase()],
    ['Calculation Breakdown', fine.calculationDetail],
    ['Total Fine Amount', formatRs(fine.amount)],
  ];
  if (fine.waiveReason) {
    bodyRows.push(['Waiver Reason', fine.waiveReason]);
  }

  autoTable(doc, {
    startY: (doc as jsPDF & { lastAutoTable?: { finalY: number } }).lastAutoTable
      ? ((doc as jsPDF & { lastAutoTable: { finalY: number } }).lastAutoTable.finalY + 8)
      : 60,
    head: [['Field', 'Details']],
    body: bodyRows,
    headStyles: { fillColor: [30, 58, 138], textColor: 255 },
    styles: { fontSize: 10, cellPadding: 4 },
    columnStyles: { 0: { fontStyle: 'bold', cellWidth: 54 } },
  });

  const afterY = ((doc as jsPDF & { lastAutoTable?: { finalY: number } }).lastAutoTable?.finalY ?? 140) + 26;
  doc.setDrawColor(148, 163, 184);
  doc.line(22, afterY, 82, afterY);
  doc.line(128, afterY, 188, afterY);
  doc.setFontSize(9);
  doc.setTextColor(71, 85, 105);
  doc.text('Student Signature', 52, afterY + 5, { align: 'center' });
  doc.text('Librarian / Cashier Signature', 158, afterY + 5, { align: 'center' });

  doc.setFontSize(8);
  doc.text(
    `Generated on ${new Date().toUTCString()} — Keep this receipt for university clearance.`,
    18,
    afterY + 18,
  );

  doc.save(`${fine.receiptNo}.pdf`);
}

export function downloadReportPdf(params: {
  title: string;
  rangeLabel: string;
  headers: string[];
  rows: string[][];
  summary: string;
  fileSlug: string;
}): void {
  const { title, rangeLabel, headers, rows, summary, fileSlug } = params;
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });

  doc.setFont('helvetica', 'bold');
  doc.setFontSize(14);
  doc.setTextColor(30, 58, 138);
  doc.text(`${UNIVERSITY_NAME} — ${title}`, 14, 16);

  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9);
  doc.setTextColor(71, 85, 105);
  doc.text(
    `Range: ${rangeLabel}  |  Records: ${rows.length}  |  Generated: ${new Date().toLocaleString('en-GB')}`,
    14,
    22,
  );

  autoTable(doc, {
    startY: 27,
    head: [headers],
    body: rows.length > 0 ? rows : [headers.map((_, i) => (i === 0 ? 'No matching records' : ''))],
    headStyles: { fillColor: [30, 58, 138], textColor: 255, fontSize: 8.5 },
    alternateRowStyles: { fillColor: [248, 250, 252] },
    styles: { fontSize: 8, cellPadding: 2.8 },
  });

  if (summary) {
    const y = ((doc as jsPDF & { lastAutoTable?: { finalY: number } }).lastAutoTable?.finalY ?? 100) + 8;
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(9);
    doc.setTextColor(30, 58, 138);
    doc.text(`Summary: ${summary}`, 14, y);
  }

  doc.save(`PTUT_${fileSlug}_${new Date().toISOString().slice(0, 10)}.pdf`);
}

export function downloadReportExcel(params: {
  title: string;
  rangeLabel: string;
  headers: string[];
  rows: (string | number)[][];
  summary: string;
  fileSlug: string;
}): void {
  const { title, rangeLabel, headers, rows, summary, fileSlug } = params;
  const sheetRows: (string | number)[][] = [
    [`${UNIVERSITY_NAME} — ${title}`],
    [`Range: ${rangeLabel} | Records: ${rows.length} | Generated: ${new Date().toLocaleString('en-GB')}`],
    [],
    headers,
    ...rows,
  ];
  if (summary) {
    sheetRows.push([]);
    sheetRows.push([`Summary: ${summary}`]);
  }

  const ws = XLSX.utils.aoa_to_sheet(sheetRows);
  ws['!cols'] = headers.map((h, i) => {
    const maxLen = Math.max(
      h.length,
      ...rows.map((r) => String(r[i] ?? '').length),
    );
    return { wch: Math.min(Math.max(maxLen + 3, 12), 40) };
  });

  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, title.slice(0, 31));
  XLSX.writeFile(wb, `PTUT_${fileSlug}_${new Date().toISOString().slice(0, 10)}.xlsx`);
}
