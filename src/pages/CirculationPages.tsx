import React, { useMemo, useState } from 'react';
import { AlertCircle, CheckCircle2, AlertTriangle } from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import { formatDate, formatDateTime, formatRs } from '../data/constants';
import type { BookCondition } from '../types/library';
import {
  ConfirmDialog,
  EmptyState,
  Field,
  Modal,
  PageHeader,
  StatusText,
  btnDangerCls,
  btnPrimaryCls,
  btnSecondaryCls,
  cardCls,
  inputCls,
  tdCls,
  thCls,
} from '../components/ui';

export function IssuePage() {
  const { db, checkEligibility, issueBook } = useLibrary();
  const [studentId, setStudentId] = useState('');
  const [copyId, setCopyId] = useState('');
  const [notes, setNotes] = useState('');
  const [confirmOpen, setConfirmOpen] = useState(false);

  const activeStudents = useMemo(
    () => db.students.filter((s) => !s.isArchived).sort((a, b) => a.rollNumber.localeCompare(b.rollNumber)),
    [db.students],
  );
  const availableCopies = useMemo(
    () =>
      db.copies
        .filter((c) => {
          if (c.status !== 'available') return false;
          const bk = db.books.find((b) => b.id === c.bookId);
          return Boolean(bk && !bk.isArchived);
        })
        .sort((a, b) => a.accessionNo.localeCompare(b.accessionNo)),
    [db.copies, db.books],
  );

  const eligibility = studentId ? checkEligibility(studentId) : null;
  const selectedStudent = db.students.find((s) => s.id === studentId);
  const selectedCopy = db.copies.find((c) => c.id === copyId);
  const selectedBook = selectedCopy ? db.books.find((b) => b.id === selectedCopy.bookId) : undefined;

  const handleConfirm = () => {
    const res = issueBook(studentId, copyId, notes);
    setConfirmOpen(false);
    if (res.ok) {
      setCopyId('');
      setNotes('');
    }
  };

  return (
    <div className="space-y-5 max-w-3xl">
      <PageHeader
        title="Issue Book Desk"
        subtitle={`Loan rules enforce max ${db.settings.maxBooksPerStudent} active books and ${db.settings.loanPeriodDays}-day loan period.`}
      />

      <div className={`${cardCls} p-6 space-y-5`}>
        <Field label="1. Select Student *">
          <select value={studentId} onChange={(e) => setStudentId(e.target.value)} className={inputCls}>
            <option value="">Choose a registered student...</option>
            {activeStudents.map((st) => (
              <option key={st.id} value={st.id}>
                {st.rollNumber} — {st.fullName} ({st.department} · Sec {st.section})
              </option>
            ))}
          </select>
        </Field>

        {eligibility && (
          <div
            className={`rounded-lg border p-4 space-y-1.5 ${
              eligibility.eligible
                ? 'border-emerald-200 dark:border-emerald-900 bg-emerald-50 dark:bg-emerald-950/50'
                : 'border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/50'
            }`}
          >
            <div className="flex items-center gap-2 font-semibold text-sm">
              {eligibility.eligible ? (
                <>
                  <CheckCircle2 className="w-4 h-4 text-emerald-700 dark:text-emerald-400" />
                  <span className="text-emerald-800 dark:text-emerald-300">
                    Student is eligible to borrow
                  </span>
                </>
              ) : (
                <>
                  <AlertCircle className="w-4 h-4 text-red-700 dark:text-red-400" />
                  <span className="text-red-800 dark:text-red-300">
                    Student is blocked from borrowing
                  </span>
                </>
              )}
            </div>
            <p className="text-xs font-mono tabular-nums text-slate-700 dark:text-slate-300">
              Active loans: {eligibility.activeCount}/{eligibility.maxAllowed} · Overdue:{' '}
              {eligibility.overdueCount} · Unpaid fines: {formatRs(eligibility.unpaidTotal)}
            </p>
            {eligibility.reasons.map((reason) => (
              <p key={reason} className="text-xs text-red-700 dark:text-red-300">
                • {reason}
              </p>
            ))}
          </div>
        )}

        <Field label="2. Select Available Physical Copy *">
          <select value={copyId} onChange={(e) => setCopyId(e.target.value)} className={inputCls}>
            <option value="">Choose accession number & title...</option>
            {availableCopies.map((cp) => {
              const bk = db.books.find((b) => b.id === cp.bookId);
              return (
                <option key={cp.id} value={cp.id}>
                  {cp.accessionNo} — {bk?.title} ({cp.shelfOverride || bk?.shelfLocation})
                </option>
              );
            })}
          </select>
        </Field>

        <Field label="Desk Remarks (optional)">
          <input
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="e.g., Issued with companion reference chart"
            className={inputCls}
          />
        </Field>

        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pt-2 border-t border-slate-200 dark:border-slate-800">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Loan period: <strong className="font-mono">{db.settings.loanPeriodDays} days</strong>
          </p>
          <button
            type="button"
            disabled={!studentId || !copyId || Boolean(eligibility && !eligibility.eligible)}
            onClick={() => setConfirmOpen(true)}
            className={btnPrimaryCls}
          >
            Review & Issue Book
          </button>
        </div>
      </div>

      <ConfirmDialog
        open={confirmOpen}
        title="Confirm Book Issue"
        description={`Issue '${selectedBook?.title ?? ''}' (${selectedCopy?.accessionNo ?? ''}) to ${selectedStudent?.fullName ?? ''} (${selectedStudent?.rollNumber ?? ''}) for ${db.settings.loanPeriodDays} days?`}
        confirmLabel="Confirm Issue"
        onCancel={() => setConfirmOpen(false)}
        onConfirm={handleConfirm}
      />
    </div>
  );
}

export function ReturnsPage() {
  const { db, previewReturn, returnBook } = useLibrary();
  const [search, setSearch] = useState('');
  const [targetLoanId, setTargetLoanId] = useState<string | null>(null);
  const [condition, setCondition] = useState<BookCondition>('good');
  const [notes, setNotes] = useState('');

  const activeLoans = useMemo(() => {
    const q = search.trim().toLowerCase();
    return db.loans
      .filter((l) => l.status === 'issued' || l.status === 'overdue')
      .filter((l) => {
        if (!q) return true;
        const st = db.students.find((s) => s.id === l.studentId);
        const cp = db.copies.find((c) => c.id === l.copyId);
        const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
        return Boolean(
          st?.fullName.toLowerCase().includes(q) ||
            st?.rollNumber.toLowerCase().includes(q) ||
            bk?.title.toLowerCase().includes(q) ||
            cp?.accessionNo.toLowerCase().includes(q),
        );
      })
      .sort((a, b) => new Date(a.dueDate).getTime() - new Date(b.dueDate).getTime());
  }, [db.loans, db.students, db.copies, db.books, search]);

  const targetLoan = db.loans.find((l) => l.id === targetLoanId);
  const targetCopy = targetLoan ? db.copies.find((c) => c.id === targetLoan.copyId) : undefined;
  const targetBook = targetCopy ? db.books.find((b) => b.id === targetCopy.bookId) : undefined;
  const preview = targetLoanId ? previewReturn(targetLoanId, condition) : null;

  const handleConfirm = () => {
    if (!targetLoanId) return;
    returnBook(targetLoanId, condition, notes);
    setTargetLoanId(null);
    setCondition('good');
    setNotes('');
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Returns & Condition Check"
        subtitle="Record return timestamp and condition to calculate late and damage fines automatically."
      />

      <input
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search student, roll no., book, or accession no..."
        className={`${inputCls} max-w-md`}
      />

      <div className={`${cardCls} overflow-x-auto`}>
        {activeLoans.length === 0 ? (
          <EmptyState message="No active issued loans right now." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className={thCls}>Book / Accession</th>
                <th className={thCls}>Student</th>
                <th className={thCls}>Issued</th>
                <th className={thCls}>Issued By</th>
                <th className={thCls}>Due Date</th>
                <th className={thCls}>Status</th>
                <th className={`${thCls} text-right`}>Action</th>
              </tr>
            </thead>
            <tbody>
              {activeLoans.map((ln) => {
                const st = db.students.find((s) => s.id === ln.studentId);
                const cp = db.copies.find((c) => c.id === ln.copyId);
                const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
                return (
                  <tr key={ln.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className={tdCls}>
                      <div className="font-semibold">{bk?.title ?? '—'}</div>
                      <div className="text-xs font-mono text-slate-500 dark:text-slate-400">
                        {cp?.accessionNo ?? '—'}
                      </div>
                    </td>
                    <td className={tdCls}>
                      <div className="font-medium">{st?.fullName ?? '—'}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {st?.rollNumber} · Sec {st?.section}
                      </div>
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {formatDateTime(ln.issuedAt)}
                    </td>
                    <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300 whitespace-nowrap`}>
                      {ln.issuedByName || '—'}
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {formatDate(ln.dueDate)}
                    </td>
                    <td className={tdCls}>
                      <StatusText value={ln.status} />
                    </td>
                    <td className={`${tdCls} text-right`}>
                      <button
                        type="button"
                        onClick={() => {
                          setTargetLoanId(ln.id);
                          setCondition('good');
                          setNotes('');
                        }}
                        className={`${btnPrimaryCls} py-1.5 px-3 text-xs`}
                      >
                        Process Return
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <Modal
        open={Boolean(targetLoan)}
        title="Process Book Return"
        onClose={() => setTargetLoanId(null)}
        maxWidth="max-w-lg"
      >
        <div className="space-y-4">
          <div className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            {targetBook?.title} ({targetCopy?.accessionNo})
          </div>

          <Field label="Returned Book Condition">
            <select
              value={condition}
              onChange={(e) => setCondition(e.target.value as BookCondition)}
              className={inputCls}
            >
              <option value="good">Good — Return to available shelf</option>
              <option value="damaged">Damaged — {db.settings.damageFinePctDamaged}% of book price</option>
              <option value="torn">Torn — {db.settings.damageFinePctTorn}% of book price</option>
            </select>
          </Field>

          {preview && (
            <div className="rounded-lg bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 p-4 space-y-2 text-sm">
              <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                Automated Fine Preview
              </div>
              <div className="flex justify-between">
                <span>Late Return ({preview.lateDays} day(s))</span>
                <span className="font-mono tabular-nums font-semibold">{formatRs(preview.lateAmount)}</span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">{preview.lateDetail}</p>
              <div className="flex justify-between pt-1">
                <span>Damage Assessment</span>
                <span className="font-mono tabular-nums font-semibold">{formatRs(preview.damageAmount)}</span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">{preview.damageDetail}</p>
              <div className="flex justify-between pt-2 border-t border-slate-200 dark:border-slate-700 font-bold">
                <span>Total Fine to Apply</span>
                <span className="font-mono tabular-nums text-red-700 dark:text-red-400">
                  {formatRs(preview.totalAmount)}
                </span>
              </div>
            </div>
          )}

          <Field label="Condition / Return Notes">
            <input
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Inspect spine, cover, and pages..."
              className={inputCls}
            />
          </Field>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setTargetLoanId(null)} className={btnSecondaryCls}>
              Cancel
            </button>
            <button type="button" onClick={handleConfirm} className={btnPrimaryCls}>
              Confirm Return
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export function LostPage() {
  const { db, markCopyLost, recoverLostCopy } = useLibrary();
  const [reportOpen, setReportOpen] = useState(false);
  const [copyId, setCopyId] = useState('');
  const [reason, setReason] = useState('');
  const [formError, setFormError] = useState('');

  const [recoverId, setRecoverId] = useState<string | null>(null);
  const [recoverCondition, setRecoverCondition] = useState<BookCondition>('good');
  const [waiveFine, setWaiveFine] = useState(true);
  const [recoverNotes, setRecoverNotes] = useState('');

  const eligibleCopies = useMemo(
    () =>
      db.copies
        .filter((c) => c.status !== 'lost' && c.status !== 'archived')
        .sort((a, b) => a.accessionNo.localeCompare(b.accessionNo)),
    [db.copies],
  );

  const handleReport = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    if (!copyId) {
      setFormError('Select a physical copy.');
      return;
    }
    const res = markCopyLost(copyId, reason);
    if (!res.ok) {
      setFormError(res.message);
      return;
    }
    setReportOpen(false);
    setCopyId('');
    setReason('');
  };

  const handleRecover = () => {
    if (!recoverId) return;
    recoverLostCopy(recoverId, recoverCondition, waiveFine, recoverNotes);
    setRecoverId(null);
    setRecoverCondition('good');
    setWaiveFine(true);
    setRecoverNotes('');
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Lost & Misplaced Books"
        subtitle={`Marks copy lost, charges book price + ${formatRs(db.settings.lostProcessingCharge)} processing fee if issued, and supports recovery later.`}
        actions={
          <button
            type="button"
            onClick={() => {
              setFormError('');
              setReportOpen(true);
            }}
            className={btnDangerCls}
          >
            <AlertTriangle className="w-4 h-4" />
            Report Lost Copy
          </button>
        }
      />

      <div className={`${cardCls} overflow-x-auto`}>
        {db.lossRecords.length === 0 ? (
          <EmptyState message="No lost or misplaced books recorded." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className={thCls}>Book / Accession</th>
                <th className={thCls}>Responsible</th>
                <th className={thCls}>Reason</th>
                <th className={thCls}>Reported</th>
                <th className={thCls}>Status</th>
                <th className={thCls}>Recovered</th>
                <th className={`${thCls} text-right`}>Action</th>
              </tr>
            </thead>
            <tbody>
              {db.lossRecords.map((rec) => {
                const cp = db.copies.find((c) => c.id === rec.copyId);
                const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
                const st = rec.studentId ? db.students.find((s) => s.id === rec.studentId) : undefined;
                return (
                  <tr key={rec.id}>
                    <td className={tdCls}>
                      <div className="font-semibold">{bk?.title ?? '—'}</div>
                      <div className="text-xs font-mono text-slate-500 dark:text-slate-400">
                        {cp?.accessionNo ?? '—'}
                      </div>
                    </td>
                    <td className={`${tdCls} text-xs`}>
                      {st ? `${st.fullName} (${st.rollNumber})` : 'Shelf Inventory'}
                    </td>
                    <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300 max-w-xs`}>
                      {rec.reason}
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {formatDate(rec.reportedAt)}
                    </td>
                    <td className={tdCls}>
                      <StatusText value={rec.status} />
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {formatDate(rec.recoveredAt)}
                    </td>
                    <td className={`${tdCls} text-right`}>
                      {rec.status === 'lost' ? (
                        <button
                          type="button"
                          onClick={() => setRecoverId(rec.id)}
                          className="rounded-md border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer whitespace-nowrap"
                        >
                          Recover Copy
                        </button>
                      ) : (
                        <span className="text-xs text-emerald-700 dark:text-emerald-400 capitalize">
                          Found ({rec.recoveredCondition})
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <Modal open={reportOpen} title="Report Book as Lost / Misplaced" onClose={() => setReportOpen(false)} maxWidth="max-w-lg">
        <form onSubmit={handleReport} className="space-y-4">
          {formError && <p className="text-xs text-red-600 dark:text-red-400">{formError}</p>}
          <Field label="Select Physical Copy *">
            <select value={copyId} onChange={(e) => setCopyId(e.target.value)} className={inputCls}>
              <option value="">Choose accession copy...</option>
              {eligibleCopies.map((cp) => {
                const bk = db.books.find((b) => b.id === cp.bookId);
                return (
                  <option key={cp.id} value={cp.id}>
                    {cp.accessionNo} — {bk?.title} ({cp.status})
                  </option>
                );
              })}
            </select>
          </Field>
          <Field label="Reason / Details *">
            <textarea
              rows={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Explain how or when the copy went missing..."
              className={inputCls}
            />
          </Field>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setReportOpen(false)} className={btnSecondaryCls}>
              Cancel
            </button>
            <button type="submit" className={btnDangerCls}>
              Mark Lost & Apply Fine
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(recoverId)} title="Recover Lost Book Copy" onClose={() => setRecoverId(null)} maxWidth="max-w-md">
        <div className="space-y-4">
          <Field label="Condition When Found">
            <select
              value={recoverCondition}
              onChange={(e) => setRecoverCondition(e.target.value as BookCondition)}
              className={inputCls}
            >
              <option value="good">Good — Restore as available</option>
              <option value="damaged">Damaged — Send to repair queue</option>
              <option value="torn">Torn — Send to repair queue</option>
            </select>
          </Field>
          <label className="flex items-start gap-2.5 text-sm text-slate-700 dark:text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={waiveFine}
              onChange={(e) => setWaiveFine(e.target.checked)}
              className="mt-1 rounded border-slate-300"
            />
            <span>Automatically waive any unpaid replacement fine tied to this loss record.</span>
          </label>
          <Field label="Recovery Notes">
            <input
              value={recoverNotes}
              onChange={(e) => setRecoverNotes(e.target.value)}
              placeholder="Returned later / found on campus"
              className={inputCls}
            />
          </Field>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setRecoverId(null)} className={btnSecondaryCls}>
              Cancel
            </button>
            <button type="button" onClick={handleRecover} className={btnPrimaryCls}>
              Confirm Recovery
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
