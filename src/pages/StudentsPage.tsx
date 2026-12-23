import React, { useMemo, useState } from 'react';
import { ArrowLeft, UserPlus } from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import { DEPARTMENTS, SECTIONS, SEMESTERS, formatDate, formatDateTime, formatRs } from '../data/constants';
import type { Student } from '../types/library';
import {
  ConfirmDialog,
  EmptyState,
  Field,
  KpiCard,
  Modal,
  PageHeader,
  StatusText,
  btnPrimaryCls,
  btnSecondaryCls,
  cardCls,
  inputCls,
  tdCls,
  thCls,
} from '../components/ui';

export function StudentsPage({ onViewProfile }: { onViewProfile: (studentId: string) => void }) {
  const { db, saveStudent, archiveStudent, getStudentUnpaidTotal } = useLibrary();
  const [search, setSearch] = useState('');
  const [dept, setDept] = useState('All');
  const [semester, setSemester] = useState('All');
  const [section, setSection] = useState('All');

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Student | null>(null);
  const [formError, setFormError] = useState('');
  const [fRoll, setFRoll] = useState('');
  const [fName, setFName] = useState('');
  const [fDept, setFDept] = useState(DEPARTMENTS[0]);
  const [fSem, setFSem] = useState('1');
  const [fSec, setFSec] = useState('A');
  const [fEmail, setFEmail] = useState('');
  const [fPhone, setFPhone] = useState('');

  const [archiveTarget, setArchiveTarget] = useState<Student | null>(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return db.students
      .filter((s) => !s.isArchived)
      .filter((s) => dept === 'All' || s.department === dept)
      .filter(
        (s) =>
          semester === 'All' ||
          (semester === 'Not set' ? s.semester === null : s.semester === Number(semester)),
      )
      .filter((s) => section === 'All' || s.section === section)
      .filter(
        (s) =>
          !q ||
          s.fullName.toLowerCase().includes(q) ||
          s.rollNumber.toLowerCase().includes(q) ||
          s.email.toLowerCase().includes(q) ||
          s.department.toLowerCase().includes(q),
      )
      .sort((a, b) => a.rollNumber.localeCompare(b.rollNumber));
  }, [db.students, search, dept, semester, section]);

  const openAdd = () => {
    setEditing(null);
    setFormError('');
    setFRoll('');
    setFName('');
    setFDept(DEPARTMENTS[0]);
    setFSem('');
    setFSec('A');
    setFEmail('');
    setFPhone('');
    setModalOpen(true);
  };

  const openEdit = (st: Student) => {
    setEditing(st);
    setFormError('');
    setFRoll(st.rollNumber);
    setFName(st.fullName);
    setFDept(st.department);
    setFSem(st.semester !== null ? String(st.semester) : '');
    setFSec(st.section);
    setFEmail(st.email);
    setFPhone(st.phone);
    setModalOpen(true);
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    const res = saveStudent({
      id: editing?.id,
      rollNumber: fRoll,
      fullName: fName,
      department: fDept,
      semester: fSem === '' ? null : Number(fSem),
      section: fSec,
      email: fEmail,
      phone: fPhone,
    });
    if (!res.ok) {
      setFormError(res.message);
      return;
    }
    setModalOpen(false);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Students Directory"
        subtitle="Manage student records and click any profile to inspect full borrowing and fine history."
        actions={
          <button type="button" onClick={openAdd} className={btnPrimaryCls}>
            <UserPlus className="w-4 h-4" />
            Add Student
          </button>
        }
      />

      <div className="flex flex-wrap items-center gap-3">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search name, roll number, email..."
          className={`${inputCls} max-w-xs`}
        />
        <select
          value={dept}
          onChange={(e) => setDept(e.target.value)}
          className={`${inputCls} w-auto min-w-[200px]`}
        >
          <option value="All">All Departments</option>
          {DEPARTMENTS.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
        <select
          value={semester}
          onChange={(e) => setSemester(e.target.value)}
          className={`${inputCls} w-auto`}
        >
          <option value="All">All Semesters</option>
          <option value="Not set">Not set</option>
          {SEMESTERS.map((s) => (
            <option key={s} value={String(s)}>
              Sem {s}
            </option>
          ))}
        </select>
        <select
          value={section}
          onChange={(e) => setSection(e.target.value)}
          className={`${inputCls} w-auto`}
        >
          <option value="All">All Sections</option>
          {SECTIONS.map((s) => (
            <option key={s} value={s}>
              Sec {s}
            </option>
          ))}
        </select>
      </div>

      <div className={`${cardCls} overflow-x-auto`}>
        {filtered.length === 0 ? (
          <EmptyState message="No students match your current filters." />
        ) : (
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className={thCls}>Roll No.</th>
                <th className={thCls}>Student & Contact</th>
                <th className={thCls}>Department</th>
                <th className={thCls}>Sem / Sec</th>
                <th className={`${thCls} text-right`}>Active</th>
                <th className={`${thCls} text-right`}>Unpaid Fines</th>
                <th className={`${thCls} text-right`}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((st) => {
                const activeCount = db.loans.filter(
                  (l) => l.studentId === st.id && (l.status === 'issued' || l.status === 'overdue'),
                ).length;
                const unpaid = getStudentUnpaidTotal(st.id);
                return (
                  <tr key={st.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className={tdCls}>
                      <button
                        type="button"
                        onClick={() => onViewProfile(st.id)}
                        className="font-mono tabular-nums text-xs font-semibold text-blue-900 dark:text-blue-400 hover:underline cursor-pointer whitespace-nowrap"
                      >
                        {st.rollNumber}
                      </button>
                    </td>
                    <td className={tdCls}>
                      <div className="font-semibold text-slate-900 dark:text-slate-100">{st.fullName}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {st.email || '—'} · {st.phone || '—'}
                      </div>
                    </td>
                    <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300`}>{st.department}</td>
                    <td className={`${tdCls} tabular-nums text-xs whitespace-nowrap`}>
                      {st.semester !== null ? `Sem ${st.semester}` : '—'} · Sec {st.section}
                    </td>
                    <td className={`${tdCls} text-right font-mono tabular-nums text-xs`}>{activeCount}</td>
                    <td
                      className={`${tdCls} text-right font-mono tabular-nums text-xs font-semibold whitespace-nowrap ${
                        unpaid > 0
                          ? 'text-red-700 dark:text-red-400'
                          : 'text-slate-500 dark:text-slate-400'
                      }`}
                    >
                      {formatRs(unpaid)}
                    </td>
                    <td className={`${tdCls} text-right`}>
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => onViewProfile(st.id)}
                          className="rounded-md border border-slate-300 dark:border-slate-700 px-2.5 py-1 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                        >
                          Profile
                        </button>
                        <button
                          type="button"
                          onClick={() => openEdit(st)}
                          className="rounded-md px-2 py-1 text-xs font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => setArchiveTarget(st)}
                          className="rounded-md px-2 py-1 text-xs font-medium text-red-700 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/50 cursor-pointer"
                        >
                          Archive
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <Modal
        open={modalOpen}
        title={editing ? 'Edit Student Profile' : 'Register New Student'}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formError && (
            <div className="rounded-lg border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/60 px-3 py-2 text-sm text-red-700 dark:text-red-300">
              {formError}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Roll Number *">
              <input
                value={fRoll}
                onChange={(e) => setFRoll(e.target.value)}
                placeholder="PTUT-SET-24-050"
                className={inputCls}
              />
            </Field>
            <Field label="Full Name *">
              <input value={fName} onChange={(e) => setFName(e.target.value)} className={inputCls} />
            </Field>
            <Field label="Department">
              <select value={fDept} onChange={(e) => setFDept(e.target.value)} className={inputCls}>
                {DEPARTMENTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Semester (Optional)">
              <select value={fSem} onChange={(e) => setFSem(e.target.value)} className={inputCls}>
                <option value="">Not set</option>
                {SEMESTERS.map((s) => (
                  <option key={s} value={String(s)}>
                    Semester {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Section">
              <select value={fSec} onChange={(e) => setFSec(e.target.value)} className={inputCls}>
                {SECTIONS.map((s) => (
                  <option key={s} value={s}>
                    Section {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Contact Phone (Optional)">
              <input
                value={fPhone}
                onChange={(e) => setFPhone(e.target.value)}
                placeholder="0300-0000000"
                className={inputCls}
              />
            </Field>
          </div>
          <Field label="University Email (Optional)">
            <input
              type="email"
              value={fEmail}
              onChange={(e) => setFEmail(e.target.value)}
              placeholder="name@ptut.edu.pk"
              className={inputCls}
            />
          </Field>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className={btnSecondaryCls}>
              Cancel
            </button>
            <button type="submit" className={btnPrimaryCls}>
              Save Student
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(archiveTarget)}
        title="Archive Student Profile"
        description={`Archive ${archiveTarget?.fullName ?? ''} (${archiveTarget?.rollNumber ?? ''})? Their full historical loans and fine records remain preserved.`}
        confirmLabel="Confirm Archive"
        danger
        onCancel={() => setArchiveTarget(null)}
        onConfirm={() => {
          if (archiveTarget) archiveStudent(archiveTarget.id);
          setArchiveTarget(null);
        }}
      />
    </div>
  );
}

export function StudentProfilePage({
  studentId,
  onBack,
}: {
  studentId: string;
  onBack: () => void;
}) {
  const { db, getStudentUnpaidTotal } = useLibrary();
  const student = db.students.find((s) => s.id === studentId);

  if (!student) {
    return (
      <div className="space-y-4">
        <button type="button" onClick={onBack} className={btnSecondaryCls}>
          <ArrowLeft className="w-4 h-4" />
          Back to Students
        </button>
        <EmptyState message="Student profile not found." />
      </div>
    );
  }

  const loans = db.loans
    .filter((l) => l.studentId === student.id)
    .sort((a, b) => new Date(b.issuedAt).getTime() - new Date(a.issuedAt).getTime());
  const fines = db.fines
    .filter((f) => f.studentId === student.id)
    .sort((a, b) => new Date(b.issuedAt).getTime() - new Date(a.issuedAt).getTime());
  const activeCount = loans.filter((l) => l.status === 'issued' || l.status === 'overdue').length;
  const unpaid = getStudentUnpaidTotal(student.id);

  return (
    <div className="space-y-6">
      <PageHeader
        title={student.fullName}
        subtitle={`${student.rollNumber} · ${student.department} · Semester ${student.semester ?? '—'} · Section ${student.section}`}
        actions={
          <button type="button" onClick={onBack} className={btnSecondaryCls}>
            <ArrowLeft className="w-4 h-4" />
            Back to Students
          </button>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Email"
          value={student.email ? student.email.split('@')[0] : '—'}
          subtext={student.email || 'Not provided'}
        />
        <KpiCard label="Contact Phone" value={student.phone || '—'} subtext={student.faculty} />
        <KpiCard label="Active Loans" value={activeCount} subtext={`${loans.length} total loans`} tone="info" />
        <KpiCard label="Unpaid Fines" value={formatRs(unpaid)} subtext="Outstanding balance" tone="warn" />
      </div>

      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
          Full Borrowing History
        </h2>
        <div className={`${cardCls} overflow-x-auto`}>
          {loans.length === 0 ? (
            <EmptyState message="No borrowing history recorded for this student." />
          ) : (
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className={thCls}>Book</th>
                  <th className={thCls}>Accession</th>
                  <th className={thCls}>Issued</th>
                  <th className={thCls}>Issued By</th>
                  <th className={thCls}>Due</th>
                  <th className={thCls}>Returned</th>
                  <th className={thCls}>Received By</th>
                  <th className={thCls}>Condition</th>
                  <th className={thCls}>Status</th>
                </tr>
              </thead>
              <tbody>
                {loans.map((ln) => {
                  const cp = db.copies.find((c) => c.id === ln.copyId);
                  const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
                  return (
                    <tr key={ln.id}>
                      <td className={`${tdCls} font-semibold`}>{bk?.title ?? '—'}</td>
                      <td className={`${tdCls} font-mono tabular-nums text-xs`}>{cp?.accessionNo ?? '—'}</td>
                      <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                        {formatDateTime(ln.issuedAt)}
                      </td>
                      <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300 whitespace-nowrap`}>
                        {ln.issuedByName || '—'}
                      </td>
                      <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                        {formatDate(ln.dueDate)}
                      </td>
                      <td className={`${tdCls} font-mono tabular-nums text-xs whitespace-nowrap`}>
                        {ln.returnedAt ? formatDateTime(ln.returnedAt) : '—'}
                      </td>
                      <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300 whitespace-nowrap`}>
                        {ln.returnedToName || '—'}
                      </td>
                      <td className={tdCls}>
                        <StatusText value={ln.returnCondition ?? '—'} />
                      </td>
                      <td className={tdCls}>
                        <StatusText value={ln.status} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">Fine History</h2>
        <div className={`${cardCls} overflow-x-auto`}>
          {fines.length === 0 ? (
            <EmptyState message="No fines recorded for this student." />
          ) : (
            <table className="w-full border-collapse">
              <thead>
                <tr>
                  <th className={thCls}>Receipt</th>
                  <th className={thCls}>Type</th>
                  <th className={`${thCls} text-right`}>Amount</th>
                  <th className={thCls}>Calculation</th>
                  <th className={thCls}>Status</th>
                  <th className={thCls}>Paid Date</th>
                </tr>
              </thead>
              <tbody>
                {fines.map((f) => (
                  <tr key={f.id}>
                    <td className={`${tdCls} font-mono tabular-nums font-semibold text-xs`}>
                      {f.receiptNo}
                    </td>
                    <td className={`${tdCls} capitalize`}>{f.fineType}</td>
                    <td className={`${tdCls} text-right font-mono tabular-nums font-semibold`}>
                      {formatRs(f.amount)}
                    </td>
                    <td className={`${tdCls} text-xs text-slate-600 dark:text-slate-300`}>
                      {f.calculationDetail}
                    </td>
                    <td className={tdCls}>
                      <StatusText value={f.status} />
                    </td>
                    <td className={`${tdCls} font-mono tabular-nums text-xs`}>
                      {formatDate(f.paidAt)}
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
