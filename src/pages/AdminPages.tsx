import React, { useMemo, useState } from 'react';
import { Download, FileSpreadsheet, FileText, RotateCcw } from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import {
  DEPARTMENTS,
  SECTIONS,
  formatActionLabel,
  formatDate,
  formatDateTime,
  formatRs,
} from '../data/constants';
import { downloadReportExcel, downloadReportPdf } from '../utils/exports';
import {
  ConfirmDialog,
  EmptyState,
  Field,
  PageHeader,
  btnDangerCls,
  btnPrimaryCls,
  btnSecondaryCls,
  cardCls,
  inputCls,
  tdCls,
  thCls,
} from '../components/ui';
import type { LibraryDatabase } from '../types/library';

function downloadMigrationBackup(db: LibraryDatabase) {
  const backup = {
    format: 'ptut-library-browser-backup',
    version: 1,
    exportedAt: new Date().toISOString(),
    data: db,
  };
  const blob = new Blob([JSON.stringify(backup, null, 2)], {
    type: 'application/json',
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `ptut-library-backup-${new Date().toISOString().slice(0, 10)}.json`;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function ActivityPage() {
  const { db } = useLibrary();
  const [search, setSearch] = useState('');
  const [dept, setDept] = useState('All');
  const [section, setSection] = useState('All');
  const [action, setAction] = useState('All');
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');

  const actions = useMemo(() => {
    const uniq = new Set(db.activityLogs.map((a) => a.action));
    return Array.from(uniq).sort();
  }, [db.activityLogs]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return db.activityLogs.filter((lg) => {
      if (dept !== 'All' && lg.department !== dept) return false;
      if (section !== 'All' && lg.section !== section) return false;
      if (action !== 'All' && lg.action !== action) return false;
      const dStr = lg.createdAt.slice(0, 10);
      if (fromDate && dStr < fromDate) return false;
      if (toDate && dStr > toDate) return false;
      if (!q) return true;
      const st = lg.studentId ? db.students.find((s) => s.id === lg.studentId) : undefined;
      const cp = lg.copyId ? db.copies.find((c) => c.id === lg.copyId) : undefined;
      return Boolean(
        lg.summary.toLowerCase().includes(q) ||
          lg.actorName.toLowerCase().includes(q) ||
          st?.fullName.toLowerCase().includes(q) ||
          st?.rollNumber.toLowerCase().includes(q) ||
          cp?.accessionNo.toLowerCase().includes(q),
      );
    });
  }, [db.activityLogs, db.students, db.copies, search, dept, section, action, fromDate, toDate]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Activity Log"
        subtitle="Append-only audit trail recording every issue, return, damage report, loss, recovery, and fine event."
      />

      <div className="flex flex-wrap items-center gap-2.5">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search student, roll no., accession..."
          className={`${inputCls} max-w-[240px]`}
        />
        <select value={dept} onChange={(e) => setDept(e.target.value)} className={`${inputCls} w-auto`}>
          <option value="All">All Departments</option>
          {DEPARTMENTS.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
        <select value={section} onChange={(e) => setSection(e.target.value)} className={`${inputCls} w-auto`}>
          <option value="All">All Sections</option>
          {SECTIONS.map((s) => (
            <option key={s} value={s}>
              Sec {s}
            </option>
          ))}
        </select>
        <select value={action} onChange={(e) => setAction(e.target.value)} className={`${inputCls} w-auto`}>
          <option value="All">All Actions</option>
          {actions.map((a) => (
            <option key={a} value={a}>
              {formatActionLabel(a)}
            </option>
          ))}
        </select>
        <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className={`${inputCls} w-auto`} />
        <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className={`${inputCls} w-auto`} />
      </div>

      <div className={`${cardCls} overflow-x-auto`}>
        {filtered.length === 0 ? (
          <EmptyState message="No activity logs match your filters." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className={thCls}>Timestamp</th>
                <th className={thCls}>Action</th>
                <th className={thCls}>Student</th>
                <th className={thCls}>Dept / Sec</th>
                <th className={thCls}>Details</th>
                <th className={thCls}>By</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((lg) => {
                const st = lg.studentId ? db.students.find((s) => s.id === lg.studentId) : undefined;
                return (
                  <tr key={lg.id}>
                    <td className={`${tdCls} font-mono tabular-nums text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {formatDateTime(lg.createdAt)}
                    </td>
                    <td className={`${tdCls} text-xs font-semibold whitespace-nowrap`}>
                      {formatActionLabel(lg.action)}
                    </td>
                    <td className={`${tdCls} text-xs whitespace-nowrap`}>
                      {st ? `${st.fullName} (${st.rollNumber})` : '—'}
                    </td>
                    <td className={`${tdCls} text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {lg.department ? `${lg.department} / ${lg.section ?? '—'}` : '—'}
                    </td>
                    <td className={`${tdCls} text-sm text-slate-700 dark:text-slate-300`}>{lg.summary}</td>
                    <td className={`${tdCls} text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {lg.actorName}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

type ReportKind = 'issued' | 'overdue' | 'lost' | 'damaged' | 'fines';

export function ReportsPage() {
  const { db } = useLibrary();
  const [kind, setKind] = useState<ReportKind>('issued');
  const [dept, setDept] = useState('All');
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');

  const report = useMemo(() => {
    const rangeLabel = `${fromDate || 'Start'} to ${toDate || 'Today'}${dept !== 'All' ? ` | ${dept}` : ''}`;

    if (kind === 'issued' || kind === 'overdue') {
      const target = kind === 'issued' ? ['issued', 'overdue'] : ['overdue'];
      const title = kind === 'issued' ? 'Issued Books Report' : 'Overdue Books Report';
      const headers = ['Accession No.', 'Book Title', 'Student', 'Roll No.', 'Department', 'Issued', 'Due Date', 'Status'];
      const rows = db.loans
        .filter((l) => target.includes(l.status))
        .filter((l) => {
          const d = l.issuedAt.slice(0, 10);
          return (!fromDate || d >= fromDate) && (!toDate || d <= toDate);
        })
        .map((l) => {
          const st = db.students.find((s) => s.id === l.studentId);
          const cp = db.copies.find((c) => c.id === l.copyId);
          const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
          return { st, row: [cp?.accessionNo ?? '—', bk?.title ?? '—', st?.fullName ?? '—', st?.rollNumber ?? '—', st?.department ?? '—', formatDate(l.issuedAt), formatDate(l.dueDate), l.status] };
        })
        .filter((item) => dept === 'All' || item.st?.department === dept)
        .map((item) => item.row);
      return { title, rangeLabel, headers, rows, summary: `Total ${kind} loans: ${rows.length}` };
    }

    if (kind === 'lost') {
      const title = 'Lost & Misplaced Books Report';
      const headers = ['Accession No.', 'Book Title', 'Responsible', 'Department', 'Reported', 'Status', 'Recovered'];
      const rows = db.lossRecords
        .filter((r) => {
          const d = r.reportedAt.slice(0, 10);
          return (!fromDate || d >= fromDate) && (!toDate || d <= toDate);
        })
        .map((r) => {
          const cp = db.copies.find((c) => c.id === r.copyId);
          const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
          const st = r.studentId ? db.students.find((s) => s.id === r.studentId) : undefined;
          return {
            st,
            row: [
              cp?.accessionNo ?? '—',
              bk?.title ?? '—',
              st ? `${st.fullName} (${st.rollNumber})` : 'Shelf Inventory',
              st?.department ?? '—',
              formatDate(r.reportedAt),
              r.status,
              formatDate(r.recoveredAt),
            ],
          };
        })
        .filter((item) => dept === 'All' || item.st?.department === dept)
        .map((item) => item.row);
      return { title, rangeLabel, headers, rows, summary: `Total lost/recovered entries: ${rows.length}` };
    }

    if (kind === 'damaged') {
      const title = 'Damaged Books Inventory Report';
      const headers = ['Accession No.', 'Book Title', 'Category', 'Condition', 'Shelf', 'Price (Rs.)', 'Status'];
      const rows = db.copies
        .filter((c) => c.status === 'damaged')
        .map((c) => {
          const bk = db.books.find((b) => b.id === c.bookId);
          return [
            c.accessionNo,
            bk?.title ?? '—',
            bk?.category ?? '—',
            c.condition,
            c.shelfOverride || bk?.shelfLocation || '—',
            bk ? bk.price.toFixed(2) : '0.00',
            c.status,
          ];
        });
      return { title, rangeLabel, headers, rows, summary: `Total damaged physical copies: ${rows.length}` };
    }

    const title = 'Fine Collection Report';
    const headers = ['Receipt No.', 'Student', 'Roll No.', 'Department', 'Type', 'Amount (Rs.)', 'Status', 'Issued', 'Paid'];
    let paid = 0;
    let unpaid = 0;
    let waived = 0;
    const rows = db.fines
      .filter((f) => {
        const d = f.issuedAt.slice(0, 10);
        return (!fromDate || d >= fromDate) && (!toDate || d <= toDate);
      })
      .map((f) => ({ f, st: db.students.find((s) => s.id === f.studentId) }))
      .filter((x) => dept === 'All' || x.st?.department === dept)
      .map(({ f, st }) => {
        if (f.status === 'paid') paid += f.amount;
        else if (f.status === 'unpaid') unpaid += f.amount;
        else waived += f.amount;
        return [
          f.receiptNo,
          st?.fullName ?? '—',
          st?.rollNumber ?? '—',
          st?.department ?? '—',
          f.fineType,
          f.amount.toFixed(2),
          f.status,
          formatDate(f.issuedAt),
          formatDate(f.paidAt),
        ];
      });
    return {
      title,
      rangeLabel,
      headers,
      rows,
      summary: `Paid: ${formatRs(paid)} | Unpaid: ${formatRs(unpaid)} | Waived: ${formatRs(waived)}`,
    };
  }, [db, kind, dept, fromDate, toDate]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Reports & Exports"
        subtitle="Preview filtered institutional reports and export directly to PDF or Excel (.xlsx)."
        actions={
          <>
            <button
              type="button"
              onClick={() =>
                downloadReportPdf({
                  title: report.title,
                  rangeLabel: report.rangeLabel,
                  headers: report.headers,
                  rows: report.rows,
                  summary: report.summary,
                  fileSlug: kind,
                })
              }
              className={btnPrimaryCls}
            >
              <FileText className="w-4 h-4" />
              Export PDF
            </button>
            <button
              type="button"
              onClick={() =>
                downloadReportExcel({
                  title: report.title,
                  rangeLabel: report.rangeLabel,
                  headers: report.headers,
                  rows: report.rows,
                  summary: report.summary,
                  fileSlug: kind,
                })
              }
              className={btnSecondaryCls}
            >
              <FileSpreadsheet className="w-4 h-4" />
              Export Excel
            </button>
          </>
        }
      />

      <div className="flex flex-wrap items-center gap-3">
        <select value={kind} onChange={(e) => setKind(e.target.value as ReportKind)} className={`${inputCls} w-auto`}>
          <option value="issued">Issued Books Report</option>
          <option value="overdue">Overdue Books Report</option>
          <option value="lost">Lost & Misplaced Report</option>
          <option value="damaged">Damaged Books Report</option>
          <option value="fines">Fine Collection Report</option>
        </select>
        <select value={dept} onChange={(e) => setDept(e.target.value)} className={`${inputCls} w-auto`}>
          <option value="All">All Departments</option>
          {DEPARTMENTS.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
        <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className={`${inputCls} w-auto`} />
        <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className={`${inputCls} w-auto`} />
      </div>

      <p className="text-sm font-mono tabular-nums font-semibold text-blue-900 dark:text-blue-400">
        {report.summary}
      </p>

      <div className={`${cardCls} overflow-x-auto`}>
        {report.rows.length === 0 ? (
          <EmptyState message="No records match the selected report filters." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                {report.headers.map((h) => (
                  <th key={h} className={thCls}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.rows.map((row, idx) => (
                <tr key={idx}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} className={`${tdCls} text-xs whitespace-nowrap`}>
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

export function SettingsPage() {
  const { db, updateSettings, resetDemoData } = useLibrary();
  const [loanDays, setLoanDays] = useState(String(db.settings.loanPeriodDays));
  const [maxBooks, setMaxBooks] = useState(String(db.settings.maxBooksPerStudent));
  const [lateRate, setLateRate] = useState(String(db.settings.lateFinePerDay));
  const [damagePct, setDamagePct] = useState(String(db.settings.damageFinePctDamaged));
  const [tornPct, setTornPct] = useState(String(db.settings.damageFinePctTorn));
  const [lostCharge, setLostCharge] = useState(String(db.settings.lostProcessingCharge));
  const [blockOverdue, setBlockOverdue] = useState(db.settings.blockOnOverdue);
  const [blockUnpaid, setBlockUnpaid] = useState(db.settings.blockOnUnpaidFines);
  const [error, setError] = useState('');
  const [resetOpen, setResetOpen] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    const res = updateSettings({
      loanPeriodDays: Number(loanDays),
      maxBooksPerStudent: Number(maxBooks),
      lateFinePerDay: Number(lateRate),
      damageFinePctDamaged: Number(damagePct),
      damageFinePctTorn: Number(tornPct),
      lostProcessingCharge: Number(lostCharge),
      blockOnOverdue: blockOverdue,
      blockOnUnpaidFines: blockUnpaid,
    });
    if (!res.ok) setError(res.message);
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader
        title="Library Rules & Settings"
        subtitle="Edits take effect immediately for all new issues, returns, damage assessments, and lost fines."
        actions={
          <>
            <button type="button" onClick={() => downloadMigrationBackup(db)} className={btnSecondaryCls}>
              <Download className="w-4 h-4" />
              Download Migration Backup
            </button>
            <button type="button" onClick={() => setResetOpen(true)} className={btnSecondaryCls}>
              <RotateCcw className="w-4 h-4" />
              Reset Demo Data
            </button>
          </>
        }
      />

      <form onSubmit={handleSave} className={`${cardCls} p-6 space-y-5`}>
        {error && (
          <div className="rounded-lg border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/60 px-3 py-2 text-sm text-red-700 dark:text-red-300">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="Loan Period (days)">
            <input type="number" min="1" value={loanDays} onChange={(e) => setLoanDays(e.target.value)} className={inputCls} />
          </Field>
          <Field label="Maximum Books per Student">
            <input type="number" min="1" value={maxBooks} onChange={(e) => setMaxBooks(e.target.value)} className={inputCls} />
          </Field>
          <Field label="Late Fine (Rs. per day)">
            <input type="number" min="0" step="0.01" value={lateRate} onChange={(e) => setLateRate(e.target.value)} className={inputCls} />
          </Field>
          <Field label="Lost Book Processing Charge (Rs.)">
            <input type="number" min="0" step="0.01" value={lostCharge} onChange={(e) => setLostCharge(e.target.value)} className={inputCls} />
          </Field>
          <Field label="Damage Fine — 'damaged' (% of price)">
            <input type="number" min="0" max="100" value={damagePct} onChange={(e) => setDamagePct(e.target.value)} className={inputCls} />
          </Field>
          <Field label="Damage Fine — 'torn' (% of price)">
            <input type="number" min="0" max="100" value={tornPct} onChange={(e) => setTornPct(e.target.value)} className={inputCls} />
          </Field>
        </div>

        <div className="pt-4 border-t border-slate-200 dark:border-slate-800 space-y-2.5">
          <label className="flex items-center gap-2.5 text-sm text-slate-700 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={blockOverdue}
              onChange={(e) => setBlockOverdue(e.target.checked)}
              className="rounded border-slate-300"
            />
            Block new book issue if student has overdue books
          </label>
          <label className="flex items-center gap-2.5 text-sm text-slate-700 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={blockUnpaid}
              onChange={(e) => setBlockUnpaid(e.target.checked)}
              className="rounded border-slate-300"
            />
            Block new book issue if student has unpaid fines
          </label>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pt-4 border-t border-slate-200 dark:border-slate-800">
          <p className="text-xs font-mono text-slate-500 dark:text-slate-400">
            Last updated: {formatDateTime(db.settings.updatedAt)} · {db.settings.updatedByName}
          </p>
          <button type="submit" className={btnPrimaryCls}>
            Save Settings
          </button>
        </div>
      </form>

      <ConfirmDialog
        open={resetOpen}
        title="Reset Sample PTUT Data"
        description="Restore all books, physical copies, students, loans, fines, and logs back to the initial PTUT sample dataset?"
        confirmLabel="Reset Data"
        danger
        onCancel={() => setResetOpen(false)}
        onConfirm={async () => {
          await resetDemoData();
          setResetOpen(false);
        }}
      />
    </div>
  );
}
