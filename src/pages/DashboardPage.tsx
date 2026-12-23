import React, { useMemo } from 'react';
import { BookCheck, BookOpen, BookUp, Clock } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useLibrary } from '../context/LibraryContext';
import { formatActionLabel, formatDate, formatDateTime, formatRs } from '../data/constants';
import type { AppView } from '../types/library';
import {
  EmptyState,
  KpiCard,
  PageHeader,
  StatusText,
  btnPrimaryCls,
  btnSecondaryCls,
  cardCls,
  tdCls,
  thCls,
} from '../components/ui';

export function AdminDashboardPage({ onNavigate }: { onNavigate: (v: AppView) => void }) {
  const { db, darkMode } = useLibrary();

  const metrics = useMemo(() => {
    const copies = db.copies.filter((c) => c.status !== 'archived');
    const available = copies.filter((c) => c.status === 'available').length;
    const issued = copies.filter((c) => c.status === 'issued').length;
    const lost = copies.filter((c) => c.status === 'lost').length;
    const damaged = copies.filter((c) => c.status === 'damaged').length;
    const totalIssued = db.loans.length;
    const returnedBooks = db.loans.filter((l) => l.status === 'returned').length;
    const pendingReturn = db.loans.filter(
      (l) => l.status === 'issued' || l.status === 'overdue',
    ).length;
    return { available, issued, lost, damaged, totalIssued, returnedBooks, pendingReturn };
  }, [db.copies, db.loans]);

  const statusData = useMemo(
    () => [
      { status: 'Available', count: metrics.available },
      { status: 'Issued', count: metrics.issued },
      { status: 'Damaged', count: metrics.damaged },
      { status: 'Lost', count: metrics.lost },
    ],
    [metrics],
  );

  const deptData = useMemo(() => {
    const map = new Map<string, number>();
    db.loans.forEach((ln) => {
      const st = db.students.find((s) => s.id === ln.studentId);
      if (!st) return;
      const short = st.department
        .replace(' Engineering Technology', '')
        .replace(' Technology', '')
        .slice(0, 14);
      map.set(short, (map.get(short) ?? 0) + 1);
    });
    return Array.from(map.entries())
      .map(([department, loans]) => ({ department, loans }))
      .sort((a, b) => b.loans - a.loans)
      .slice(0, 6);
  }, [db.loans, db.students]);

  const cards = [
    {
      label: 'Available Books',
      value: metrics.available,
      icon: BookOpen,
      iconBoxCls: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-400',
    },
    {
      label: 'Total Issued',
      value: metrics.totalIssued,
      icon: BookUp,
      iconBoxCls: 'bg-blue-50 text-blue-900 dark:bg-blue-950/70 dark:text-blue-400',
    },
    {
      label: 'Returned Books',
      value: metrics.returnedBooks,
      icon: BookCheck,
      iconBoxCls: 'bg-teal-50 text-teal-700 dark:bg-teal-950/70 dark:text-teal-400',
    },
    {
      label: 'Pending Return',
      value: metrics.pendingReturn,
      icon: Clock,
      iconBoxCls: 'bg-amber-50 text-amber-700 dark:bg-amber-950/70 dark:text-amber-400',
    },
  ];

  const axisColor = darkMode ? '#94a3b8' : '#64748b';
  const gridColor = darkMode ? '#1e293b' : '#e2e8f0';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Library Dashboard"
        subtitle="Live inventory of physical accession copies, active circulation, overdue alerts, and unpaid fines."
        actions={
          <>
            <button type="button" onClick={() => onNavigate('issue')} className={btnPrimaryCls}>
              Issue Book
            </button>
            <button type="button" onClick={() => onNavigate('returns')} className={btnSecondaryCls}>
              Process Return
            </button>
          </>
        }
      />

      <div className="relative h-32 sm:h-40 w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-900">
        <img
          src="/assets/aistudio/image_5c07ffbc.png"
          alt="Punjab Tianjin University of Technology campus building"
          className="absolute inset-0 h-full w-full object-cover object-center"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-slate-950/85 via-slate-950/50 to-slate-950/15" />
        <div className="relative z-10 flex h-full flex-col justify-end p-5 sm:p-6">
          <h2 className="text-lg sm:text-xl font-semibold tracking-tight text-white">
            Punjab Tianjin University of Technology
          </h2>
          <p className="text-xs sm:text-sm text-slate-200 mt-0.5">
            Central Library Operations · Lahore Campus
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 sm:p-6 flex flex-col gap-3"
            >
              <div className={`w-12 h-12 rounded-lg flex items-center justify-center ${card.iconBoxCls}`}>
                <Icon className="w-6 h-6" strokeWidth={2} />
              </div>
              <div className="text-3xl sm:text-4xl font-semibold tracking-tight tabular-nums text-slate-900 dark:text-slate-100 leading-none">
                {card.value}
              </div>
              <div className="text-sm font-medium text-slate-600 dark:text-slate-400">
                {card.label}
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className={`${cardCls} p-5`}>
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-4">
            Inventory by Copy Status
          </h2>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={statusData}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                <XAxis dataKey="status" tick={{ fill: axisColor, fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fill: axisColor, fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: darkMode ? '#0f172a' : '#ffffff',
                    borderColor: gridColor,
                    color: darkMode ? '#f1f5f9' : '#0f172a',
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="count" fill={darkMode ? '#3b82f6' : '#1e3a8a'} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className={`${cardCls} p-5`}>
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-4">
            Borrowing Activity by Department
          </h2>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={deptData}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                <XAxis dataKey="department" tick={{ fill: axisColor, fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: axisColor, fontSize: 12 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: darkMode ? '#0f172a' : '#ffffff',
                    borderColor: gridColor,
                    color: darkMode ? '#f1f5f9' : '#0f172a',
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="loans" fill="#b45309" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            Recent Library Activity
          </h2>
          <button
            type="button"
            onClick={() => onNavigate('activity')}
            className="text-xs font-semibold text-blue-900 dark:text-blue-400 hover:underline cursor-pointer"
          >
            View full log
          </button>
        </div>
        <div className={`${cardCls} overflow-x-auto`}>
          {db.activityLogs.length === 0 ? (
            <EmptyState message="No activity recorded yet." />
          ) : (
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className={thCls}>Action</th>
                  <th className={thCls}>Summary</th>
                  <th className={thCls}>Department</th>
                  <th className={thCls}>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {db.activityLogs.slice(0, 7).map((lg) => (
                  <tr key={lg.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className={`${tdCls} font-semibold whitespace-nowrap`}>
                      {formatActionLabel(lg.action)}
                    </td>
                    <td className={`${tdCls} text-slate-600 dark:text-slate-300`}>{lg.summary}</td>
                    <td className={`${tdCls} text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {lg.department ?? 'General'}
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap`}>
                      {formatDateTime(lg.createdAt)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </section>
    </div>
  );
}

export function StudentOverviewPage({ onNavigate }: { onNavigate: (v: AppView) => void }) {
  const { db, currentStudent, getStudentUnpaidTotal } = useLibrary();

  const myLoans = useMemo(() => {
    if (!currentStudent) return [];
    return db.loans
      .filter((l) => l.studentId === currentStudent.id)
      .sort((a, b) => new Date(b.issuedAt).getTime() - new Date(a.issuedAt).getTime());
  }, [db.loans, currentStudent]);

  const activeLoans = myLoans.filter((l) => l.status === 'issued' || l.status === 'overdue');
  const historyLoans = myLoans.filter((l) => l.status !== 'issued' && l.status !== 'overdue');
  const overdueCount = activeLoans.filter((l) => l.status === 'overdue').length;
  const unpaidTotal = currentStudent ? getStudentUnpaidTotal(currentStudent.id) : 0;

  const renderRow = (loan: (typeof myLoans)[number]) => {
    const copy = db.copies.find((c) => c.id === loan.copyId);
    const book = copy ? db.books.find((b) => b.id === copy.bookId) : undefined;
    return (
      <tr key={loan.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
        <td className={`${tdCls} font-semibold`}>{book?.title ?? 'Unknown'}</td>
        <td className={`${tdCls} font-mono tabular-nums text-xs`}>{copy?.accessionNo ?? '—'}</td>
        <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
          {formatDate(loan.issuedAt)}
        </td>
        <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
          {formatDate(loan.dueDate)}
        </td>
        <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
          {formatDate(loan.returnedAt)}
        </td>
        <td className={tdCls}>
          <StatusText value={loan.status} />
        </td>
      </tr>
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Library Overview"
        subtitle="View your currently issued books, due dates, full borrowing history, and unpaid fines."
        actions={
          <button type="button" onClick={() => onNavigate('books')} className={btnPrimaryCls}>
            Search Catalogue
          </button>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Roll Number"
          value={currentStudent?.rollNumber ?? '—'}
          subtext={currentStudent?.department}
        />
        <KpiCard label="Currently Issued" value={activeLoans.length} subtext="Active loans" tone="info" />
        <KpiCard label="Overdue Books" value={overdueCount} subtext="Return promptly" tone="danger" />
        <KpiCard label="Unpaid Fines" value={formatRs(unpaidTotal)} subtext="Clear at library desk" tone="warn" />
      </div>

      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
          Currently Issued Books
        </h2>
        <div className={`${cardCls} overflow-x-auto`}>
          {activeLoans.length === 0 ? (
            <EmptyState message="You have no active issued books." detail="Search the catalogue to check shelf availability." />
          ) : (
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className={thCls}>Book Title</th>
                  <th className={thCls}>Accession No.</th>
                  <th className={thCls}>Issued</th>
                  <th className={thCls}>Due Date</th>
                  <th className={thCls}>Returned</th>
                  <th className={thCls}>Status</th>
                </tr>
              </thead>
              <tbody>{activeLoans.map(renderRow)}</tbody>
            </table>
          )}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
          Borrowing History
        </h2>
        <div className={`${cardCls} overflow-x-auto`}>
          {historyLoans.length === 0 ? (
            <EmptyState message="No completed borrowing history yet." />
          ) : (
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className={thCls}>Book Title</th>
                  <th className={thCls}>Accession No.</th>
                  <th className={thCls}>Issued</th>
                  <th className={thCls}>Due Date</th>
                  <th className={thCls}>Returned</th>
                  <th className={thCls}>Status</th>
                </tr>
              </thead>
              <tbody>{historyLoans.map(renderRow)}</tbody>
            </table>
          )}
        </div>
      </section>
    </div>
  );
}
