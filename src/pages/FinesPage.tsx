import React, { useMemo, useState } from 'react';
import { FileDown, Printer } from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import { UNIVERSITY_CITY, UNIVERSITY_NAME, formatDate, formatRs } from '../data/constants';
import type { Fine } from '../types/library';
import { downloadFineReceiptPdf } from '../utils/exports';
import {
  ConfirmDialog,
  EmptyState,
  Field,
  KpiCard,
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

export function FinesPage() {
  const { db, isAdmin, currentStudent, payFine, waiveFine } = useLibrary();
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');

  const [payTarget, setPayTarget] = useState<Fine | null>(null);
  const [waiveTarget, setWaiveTarget] = useState<Fine | null>(null);
  const [waiveReason, setWaiveReason] = useState('');
  const [waiveError, setWaiveError] = useState('');
  const [receiptFine, setReceiptFine] = useState<Fine | null>(null);

  const visibleFines = useMemo(() => {
    const q = search.trim().toLowerCase();
    return db.fines
      .filter((f) => (isAdmin ? true : f.studentId === currentStudent?.id))
      .filter((f) => typeFilter === 'All' || f.fineType === typeFilter)
      .filter((f) => statusFilter === 'All' || f.status === statusFilter)
      .filter((f) => {
        if (!q) return true;
        const st = db.students.find((s) => s.id === f.studentId);
        return Boolean(
          f.receiptNo.toLowerCase().includes(q) ||
            st?.fullName.toLowerCase().includes(q) ||
            st?.rollNumber.toLowerCase().includes(q),
        );
      })
      .sort((a, b) => new Date(b.issuedAt).getTime() - new Date(a.issuedAt).getTime());
  }, [db.fines, db.students, isAdmin, currentStudent, typeFilter, statusFilter, search]);

  const totals = useMemo(() => {
    let unpaid = 0;
    let paid = 0;
    let waived = 0;
    visibleFines.forEach((f) => {
      if (f.status === 'unpaid') unpaid += f.amount;
      else if (f.status === 'paid') paid += f.amount;
      else waived += f.amount;
    });
    return { unpaid, paid, waived };
  }, [visibleFines]);

  const receiptStudent = receiptFine
    ? db.students.find((s) => s.id === receiptFine.studentId)
    : undefined;
  const receiptCopy = receiptFine?.copyId
    ? db.copies.find((c) => c.id === receiptFine.copyId)
    : undefined;
  const receiptBook = receiptFine?.bookId
    ? db.books.find((b) => b.id === receiptFine.bookId)
    : undefined;

  const handleWaive = () => {
    if (!waiveTarget) return;
    setWaiveError('');
    const res = waiveFine(waiveTarget.id, waiveReason);
    if (!res.ok) {
      setWaiveError(res.message);
      return;
    }
    setWaiveTarget(null);
    setWaiveReason('');
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Fines & Printable Receipts"
        subtitle="Separate late, damage, and loss fines with paid/unpaid/waived status, print view, and PDF export."
      />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KpiCard label="Unpaid Total" value={formatRs(totals.unpaid)} subtext="Pending payment" tone="danger" />
        <KpiCard label="Paid Total" value={formatRs(totals.paid)} subtext="Collected revenue" tone="ok" />
        <KpiCard label="Waived Total" value={formatRs(totals.waived)} subtext="Authorized exemptions" />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search receipt no., student, roll no..."
          className={`${inputCls} max-w-xs`}
        />
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className={`${inputCls} w-auto`}
        >
          <option value="All">All Types</option>
          <option value="late">Late Return</option>
          <option value="damage">Damage</option>
          <option value="lost">Lost Replacement</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className={`${inputCls} w-auto`}
        >
          <option value="All">All Statuses</option>
          <option value="unpaid">Unpaid</option>
          <option value="paid">Paid</option>
          <option value="waived">Waived</option>
        </select>
      </div>

      <div className={`${cardCls} overflow-x-auto`}>
        {visibleFines.length === 0 ? (
          <EmptyState message="No fines match your filters." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className={thCls}>Receipt No.</th>
                <th className={thCls}>Student</th>
                <th className={thCls}>Type</th>
                <th className={thCls}>Amount & Formula</th>
                <th className={thCls}>Status</th>
                <th className={thCls}>Paid Date</th>
                <th className={`${thCls} text-right`}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {visibleFines.map((f) => {
                const st = db.students.find((s) => s.id === f.studentId);
                return (
                  <tr key={f.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className={`${tdCls} font-mono tabular-nums font-semibold text-xs whitespace-nowrap`}>
                      {f.receiptNo}
                    </td>
                    <td className={tdCls}>
                      <div className="font-semibold text-slate-900 dark:text-slate-100">
                        {st?.fullName ?? '—'}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {st?.rollNumber} · Sec {st?.section}
                      </div>
                    </td>
                    <td className={`${tdCls} capitalize text-xs font-medium`}>{f.fineType}</td>
                    <td className={tdCls}>
                      <div className="font-mono tabular-nums font-bold text-sm">
                        {formatRs(f.amount)}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {f.calculationDetail}
                      </div>
                    </td>
                    <td className={tdCls}>
                      <StatusText value={f.status} />
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                      {formatDate(f.paidAt)}
                    </td>
                    <td className={`${tdCls} text-right`}>
                      <div className="inline-flex flex-wrap items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => setReceiptFine(f)}
                          className="rounded-md border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer whitespace-nowrap"
                        >
                          Receipt
                        </button>
                        {isAdmin && f.status === 'unpaid' && (
                          <>
                            <button
                              type="button"
                              onClick={() => setPayTarget(f)}
                              className={`${btnPrimaryCls} py-1 px-2.5 text-xs`}
                            >
                              Mark Paid
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setWaiveTarget(f);
                                setWaiveReason('');
                                setWaiveError('');
                              }}
                              className="rounded-md px-2 py-1 text-xs font-medium text-amber-700 dark:text-amber-400 hover:bg-amber-50 dark:hover:bg-amber-950/40 cursor-pointer"
                            >
                              Waive
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Pay Confirmation */}
      <ConfirmDialog
        open={Boolean(payTarget)}
        title="Confirm Fine Payment"
        description={`Mark receipt ${payTarget?.receiptNo ?? ''} (${payTarget ? formatRs(payTarget.amount) : ''}) as PAID and record today's payment timestamp?`}
        confirmLabel="Confirm Payment"
        onCancel={() => setPayTarget(null)}
        onConfirm={() => {
          if (payTarget) payFine(payTarget.id);
          setPayTarget(null);
        }}
      />

      {/* Waive Modal */}
      <Modal
        open={Boolean(waiveTarget)}
        title={`Waive Fine — ${waiveTarget?.receiptNo ?? ''}`}
        onClose={() => setWaiveTarget(null)}
        maxWidth="max-w-md"
      >
        <div className="space-y-4">
          {waiveError && <p className="text-xs text-red-600 dark:text-red-400">{waiveError}</p>}
          <Field label="Administrative Reason *">
            <textarea
              rows={3}
              value={waiveReason}
              onChange={(e) => setWaiveReason(e.target.value)}
              placeholder="e.g., Approved medical leave certificate verified."
              className={inputCls}
            />
          </Field>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setWaiveTarget(null)} className={btnSecondaryCls}>
              Cancel
            </button>
            <button type="button" onClick={handleWaive} className={btnDangerCls}>
              Confirm Waive
            </button>
          </div>
        </div>
      </Modal>

      {/* Printable Receipt Modal */}
      <Modal
        open={Boolean(receiptFine)}
        title={`Fine Receipt — ${receiptFine?.receiptNo ?? ''}`}
        onClose={() => setReceiptFine(null)}
        maxWidth="max-w-xl"
      >
        {receiptFine && (
          <div className="space-y-5">
            <div
              id="printable-receipt"
              className="rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-6 space-y-5 text-slate-900 dark:text-slate-100"
            >
              <div className="border-b border-slate-200 dark:border-slate-700 pb-4">
                <h3 className="text-lg font-bold text-blue-900 dark:text-blue-400">
                  {UNIVERSITY_NAME}
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {UNIVERSITY_CITY} · Central Library Official Fine Receipt
                </p>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <span className="text-slate-500 dark:text-slate-400">Receipt No.</span>
                  <p className="font-mono font-semibold text-sm mt-0.5">{receiptFine.receiptNo}</p>
                </div>
                <div>
                  <span className="text-slate-500 dark:text-slate-400">Status</span>
                  <p className="mt-0.5">
                    <StatusText value={receiptFine.status} />
                  </p>
                </div>
                <div>
                  <span className="text-slate-500 dark:text-slate-400">Issued Date</span>
                  <p className="font-mono mt-0.5">{formatDate(receiptFine.issuedAt)}</p>
                </div>
                <div>
                  <span className="text-slate-500 dark:text-slate-400">Payment Date</span>
                  <p className="font-mono mt-0.5">{formatDate(receiptFine.paidAt)}</p>
                </div>
              </div>

              <div className="border-t border-b border-slate-200 dark:border-slate-700 py-4 space-y-2 text-sm">
                <div className="flex justify-between gap-4">
                  <span className="text-slate-500 dark:text-slate-400">Student</span>
                  <span className="font-semibold text-right">
                    {receiptStudent?.fullName} ({receiptStudent?.rollNumber})
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-500 dark:text-slate-400">Department / Section</span>
                  <span className="text-right">
                    {receiptStudent?.department} · Sec {receiptStudent?.section}
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-500 dark:text-slate-400">Book / Accession</span>
                  <span className="text-right">
                    {receiptBook?.title ?? 'N/A'} ({receiptCopy?.accessionNo ?? 'N/A'})
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-500 dark:text-slate-400">Fine Type</span>
                  <span className="capitalize font-medium">{receiptFine.fineType}</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-slate-500 dark:text-slate-400">Breakdown</span>
                  <span className="text-right text-xs">{receiptFine.calculationDetail}</span>
                </div>
                {receiptFine.waiveReason && (
                  <div className="flex justify-between gap-4">
                    <span className="text-slate-500 dark:text-slate-400">Waiver Reason</span>
                    <span className="text-right text-xs">{receiptFine.waiveReason}</span>
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold">Total Fine Amount</span>
                <span className="font-mono tabular-nums text-xl font-bold text-blue-900 dark:text-blue-400">
                  {formatRs(receiptFine.amount)}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-8 pt-10 text-center text-xs text-slate-500 dark:text-slate-400">
                <div className="border-t border-slate-400 pt-2">Student Signature</div>
                <div className="border-t border-slate-400 pt-2">Librarian / Cashier Signature</div>
              </div>
            </div>

            <div className="flex flex-wrap justify-end gap-2 no-print">
              <button
                type="button"
                onClick={() => window.print()}
                className={btnSecondaryCls}
              >
                <Printer className="w-4 h-4" />
                Print Receipt
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadFineReceiptPdf({
                    fine: receiptFine,
                    student: receiptStudent,
                    bookTitle: receiptBook?.title,
                    accessionNo: receiptCopy?.accessionNo,
                  })
                }
                className={btnPrimaryCls}
              >
                <FileDown className="w-4 h-4" />
                Download PDF
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
