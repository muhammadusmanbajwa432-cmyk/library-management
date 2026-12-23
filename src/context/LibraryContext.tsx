import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { DEPT_TO_FACULTY, daysLateFrom, formatDate, formatRs } from '../data/constants';
import { PDF_STUDENT_ROSTER } from '../data/roster';
import { buildSeedDatabase } from '../data/seed';
import type {
  ActivityAction,
  ActivityLog,
  Book,
  BookCondition,
  BookCopy,
  Fine,
  FineType,
  LibraryDatabase,
  LibrarySettings,
  Loan,
  LossRecord,
  Student,
  UserAccount,
} from '../types/library';
import { uid } from '../utils/auth';

const DB_STORAGE_KEY = 'ptut_lms_db_v1';
const LEGACY_SESSION_STORAGE_KEY = 'ptut_lms_session_v1';
const THEME_STORAGE_KEY = 'ptut_lms_theme_v1';

const LEGACY_DEFAULT_EMAILS = new Set([
  'librarian@ptut.edu.pk',
  'usman.ali@ptut.edu.pk',
  'ayesha.khan@ptut.edu.pk',
  'bilal.ahmed@ptut.edu.pk',
]);

export interface ToastMessage {
  id: string;
  tone: 'success' | 'error';
  text: string;
}

export interface EligibilityResult {
  eligible: boolean;
  activeCount: number;
  maxAllowed: number;
  overdueCount: number;
  unpaidTotal: number;
  reasons: string[];
}

export interface ReturnPreview {
  lateDays: number;
  lateAmount: number;
  lateDetail: string;
  damageAmount: number;
  damageDetail: string;
  totalAmount: number;
}

interface ActionOutcome {
  ok: boolean;
  message: string;
}

interface SignupPayload {
  fullName: string;
  username: string;
  password: string;
  confirmPassword: string;
}

interface SignupOutcome extends ActionOutcome {
  username?: string;
}

interface LibraryContextValue {
  ready: boolean;
  db: LibraryDatabase;
  currentUser: UserAccount | null;
  currentStudent: Student | null;
  isAdmin: boolean;
  darkMode: boolean;
  toast: ToastMessage | null;
  clearToast: () => void;
  toggleDarkMode: () => void;
  signup: (payload: SignupPayload) => Promise<SignupOutcome>;
  login: (username: string, password: string) => Promise<ActionOutcome>;
  logout: () => void;
  resetDemoData: () => Promise<void>;

  // Helpers
  getStudentUnpaidTotal: (studentId: string) => number;
  checkEligibility: (studentId: string) => EligibilityResult;
  previewReturn: (loanId: string, condition: BookCondition) => ReturnPreview;

  // Books & Copies
  saveBook: (payload: {
    id?: string;
    title: string;
    author: string;
    isbn: string;
    category: string;
    publisher: string;
    edition: string;
    price: number;
    shelfLocation: string;
    description: string;
    initialCopies?: number;
  }) => ActionOutcome;
  archiveBook: (bookId: string) => ActionOutcome;
  addCopy: (bookId: string, accessionNo: string, shelfOverride: string, notes: string) => ActionOutcome;
  markCopyRepaired: (copyId: string) => ActionOutcome;

  // Students
  saveStudent: (payload: {
    id?: string;
    rollNumber: string;
    fullName: string;
    department: string;
    semester: number | null;
    section: string;
    email: string;
    phone: string;
  }) => ActionOutcome;
  archiveStudent: (studentId: string) => ActionOutcome;

  // Circulation
  issueBook: (studentId: string, copyId: string, notes: string) => ActionOutcome;
  returnBook: (loanId: string, condition: BookCondition, notes: string) => ActionOutcome;
  markCopyLost: (copyId: string, reason: string) => ActionOutcome;
  recoverLostCopy: (
    lossId: string,
    condition: BookCondition,
    waiveUnpaidFine: boolean,
    notes: string,
  ) => ActionOutcome;

  // Fines
  payFine: (fineId: string) => ActionOutcome;
  waiveFine: (fineId: string, reason: string) => ActionOutcome;

  // Settings
  updateSettings: (next: Omit<LibrarySettings, 'updatedAt' | 'updatedByName'>) => ActionOutcome;
}

const LibraryContext = createContext<LibraryContextValue | null>(null);

function promoteOverdueLoans(db: LibraryDatabase): LibraryDatabase {
  const now = Date.now();
  let changed = false;
  const nextLoans = db.loans.map((ln) => {
    if (ln.status === 'issued' && new Date(ln.dueDate).getTime() < now) {
      changed = true;
      return { ...ln, status: 'overdue' as const };
    }
    return ln;
  });
  return changed ? { ...db, loans: nextLoans } : db;
}

function mergePdfRoster(db: LibraryDatabase): { db: LibraryDatabase; added: number } {
  const existingRolls = new Set(db.students.map((s) => s.rollNumber.trim().toUpperCase()));
  const nowIso = new Date().toISOString();
  const additions: Student[] = [];
  PDF_STUDENT_ROSTER.forEach((entry, idx) => {
    const normRoll = entry.rollNumber.trim().toUpperCase();
    if (existingRolls.has(normRoll)) return;
    existingRolls.add(normRoll);
    additions.push({
      id: `st-roster-${idx + 1}`,
      rollNumber: normRoll,
      fullName: entry.fullName.trim(),
      faculty: DEPT_TO_FACULTY[entry.department] ?? 'Faculty of Business and Information Technology',
      department: entry.department,
      semester: null,
      section: entry.section.trim().toUpperCase(),
      email: '',
      phone: '',
      isArchived: false,
      createdAt: nowIso,
      updatedAt: nowIso,
    });
  });
  if (additions.length === 0) return { db, added: 0 };
  return {
    db: { ...db, students: [...db.students, ...additions] },
    added: additions.length,
  };
}

function stripLegacyAccounts(db: LibraryDatabase): { db: LibraryDatabase; removed: number } {
  const originalCount = Array.isArray(db.users) ? db.users.length : 0;
  if (originalCount === 0) return { db: { ...db, users: [] }, removed: 0 };
  const kept = db.users.filter((u) => {
    const email = (u.email ?? '').trim().toLowerCase();
    const username = (u.username ?? '').trim().toLowerCase();
    return !LEGACY_DEFAULT_EMAILS.has(email) && !LEGACY_DEFAULT_EMAILS.has(username);
  });
  return { db: { ...db, users: kept }, removed: originalCount - kept.length };
}

function formatAdminLabel(user: UserAccount | null): string {
  if (!user) return 'System';
  return user.username ? `${user.fullName} (@${user.username})` : user.fullName;
}

function nextReceiptNo(fines: Fine[]): string {
  const year = new Date().getFullYear();
  let num = fines.length + 1;
  const existing = new Set(fines.map((f) => f.receiptNo));
  while (existing.has(`RCPT-${year}-${String(num).padStart(4, '0')}`)) {
    num += 1;
  }
  return `RCPT-${year}-${String(num).padStart(4, '0')}`;
}

function nextAccessionNo(copies: BookCopy[]): string {
  const year = new Date().getFullYear();
  let num = copies.length + 101;
  const existing = new Set(copies.map((c) => c.accessionNo.toUpperCase()));
  while (existing.has(`ACC-${year}-${String(num).padStart(5, '0')}`)) {
    num += 1;
  }
  return `ACC-${year}-${String(num).padStart(5, '0')}`;
}

export function LibraryProvider({ children }: { children: React.ReactNode }) {
  const [ready, setReady] = useState(false);
  const [db, setDb] = useState<LibraryDatabase>({
    users: [],
    students: [],
    books: [],
    copies: [],
    loans: [],
    lossRecords: [],
    fines: [],
    activityLogs: [],
    settings: {
      loanPeriodDays: 14,
      maxBooksPerStudent: 3,
      lateFinePerDay: 10,
      damageFinePctDamaged: 25,
      damageFinePctTorn: 50,
      lostProcessingCharge: 500,
      blockOnOverdue: true,
      blockOnUnpaidFines: true,
      updatedAt: new Date().toISOString(),
      updatedByName: 'Legacy Import',
    },
  });
  // Keep auth session strictly in React memory (never persisted to browser storage)
  const [authToken, setAuthToken] = useState<string>('');
  const [currentUser, setCurrentUser] = useState<UserAccount | null>(null);
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    try {
      return localStorage.getItem(THEME_STORAGE_KEY) === 'dark';
    } catch {
      return false;
    }
  });
  const [toast, setToast] = useState<ToastMessage | null>(null);

  const notify = useCallback((tone: 'success' | 'error', text: string) => {
    setToast({ id: uid('toast'), tone, text });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(t);
  }, [toast]);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) root.classList.add('dark');
    else root.classList.remove('dark');
    try {
      localStorage.setItem(THEME_STORAGE_KEY, darkMode ? 'dark' : 'light');
    } catch {
      // ignore storage errors
    }
  }, [darkMode]);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        try {
          localStorage.removeItem(LEGACY_SESSION_STORAGE_KEY);
        } catch {
          // ignore
        }
        const raw = localStorage.getItem(DB_STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw) as LibraryDatabase;
          const cleaned = stripLegacyAccounts(parsed);
          const merged = mergePdfRoster(cleaned.db);
          const nextDb = promoteOverdueLoans(merged.db);
          if (merged.added > 0 || cleaned.removed > 0) {
            try {
              localStorage.setItem(DB_STORAGE_KEY, JSON.stringify(nextDb));
            } catch {
              // ignore storage quota errors
            }
          }
          if (mounted) {
            setDb(nextDb);
            setReady(true);
          }
          return;
        }
      } catch {
        // rebuild seed if corrupted
      }
      const seeded = await buildSeedDatabase();
      if (mounted) {
        setDb(promoteOverdueLoans(seeded));
        setReady(true);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  const persist = useCallback((updater: (prev: LibraryDatabase) => LibraryDatabase) => {
    setDb((prev) => {
      const next = promoteOverdueLoans(updater(prev));
      try {
        localStorage.setItem(DB_STORAGE_KEY, JSON.stringify(next));
      } catch {
        // ignore quota errors
      }
      return next;
    });
  }, []);

  const currentStudent = null;

  const isAdmin = currentUser?.role === 'admin';

  const makeLog = useCallback(
    (
      action: ActivityAction,
      summary: string,
      opts?: { student?: Student; bookId?: string; copyId?: string },
    ): ActivityLog => ({
      id: uid('act'),
      action,
      actorName: formatAdminLabel(currentUser),
      studentId: opts?.student?.id,
      bookId: opts?.bookId,
      copyId: opts?.copyId,
      department: opts?.student?.department,
      section: opts?.student?.section,
      summary,
      createdAt: new Date().toISOString(),
    }),
    [currentUser],
  );

  const requireAdmin = useCallback((): ActionOutcome | null => {
    if (!currentUser || currentUser.role !== 'admin') {
      const msg = 'Admin access is required for this action.';
      notify('error', msg);
      return { ok: false, message: msg };
    }
    return null;
  }, [currentUser, notify]);

  const signup = useCallback(async (payload: SignupPayload): Promise<SignupOutcome> => {
    try {
      const res = await fetch('/api/auth/signup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) {
        return { ok: false, message: data.message || 'Unable to create admin account.' };
      }
      return {
        ok: true,
        username: data.admin?.username ?? payload.username.trim().toLowerCase(),
        message: data.message || 'Admin account created. Please log in.',
      };
    } catch {
      return { ok: false, message: 'Network error while creating admin account.' };
    }
  }, []);

  const login = useCallback(
    async (username: string, password: string): Promise<ActionOutcome> => {
      const cleaned = username.trim();
      if (!cleaned || !password) {
        return { ok: false, message: 'Enter your username and password.' };
      }
      try {
        const res = await fetch('/api/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ username: cleaned, password }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok || !data.ok || !data.token || !data.admin) {
          return { ok: false, message: data.message || 'Invalid username or password.' };
        }
        const adminAccount: UserAccount = {
          id: data.admin.id,
          username: data.admin.username,
          fullName: data.admin.fullName,
          role: 'admin',
          isActive: true,
        };
        setAuthToken(data.token);
        setCurrentUser(adminAccount);
        notify('success', `Welcome back, ${adminAccount.fullName}.`);
        return { ok: true, message: 'Signed in.' };
      } catch {
        return { ok: false, message: 'Network error while signing in.' };
      }
    },
    [notify],
  );

  const logout = useCallback(() => {
    const token = authToken;
    setAuthToken('');
    setCurrentUser(null);
    if (token) {
      fetch('/api/auth/logout', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {
        // ignore logout network errors
      });
    }
  }, [authToken]);

  const resetDemoData = useCallback(async () => {
    const seeded = await buildSeedDatabase();
    setDb(promoteOverdueLoans(seeded));
    try {
      localStorage.setItem(DB_STORAGE_KEY, JSON.stringify(seeded));
    } catch {
      // ignore
    }
    notify('success', 'Demo PTUT dataset restored to defaults.');
  }, [notify]);

  const getStudentUnpaidTotal = useCallback(
    (studentId: string) =>
      db.fines
        .filter((f) => f.studentId === studentId && f.status === 'unpaid')
        .reduce((sum, f) => sum + f.amount, 0),
    [db.fines],
  );

  const checkEligibility = useCallback(
    (studentId: string): EligibilityResult => {
      const st = db.students.find((s) => s.id === studentId);
      const maxAllowed = db.settings.maxBooksPerStudent;
      if (!st) {
        return { eligible: false, activeCount: 0, maxAllowed, overdueCount: 0, unpaidTotal: 0, reasons: ['Student not found.'] };
      }
      const activeLoans = db.loans.filter(
        (l) => l.studentId === studentId && (l.status === 'issued' || l.status === 'overdue'),
      );
      const overdueCount = activeLoans.filter((l) => l.status === 'overdue').length;
      const unpaidTotal = getStudentUnpaidTotal(studentId);
      const reasons: string[] = [];

      if (st.isArchived) reasons.push('Student profile is archived.');
      if (activeLoans.length >= maxAllowed) {
        reasons.push(`Maximum borrowing limit reached (${activeLoans.length}/${maxAllowed} active books).`);
      }
      if (db.settings.blockOnOverdue && overdueCount > 0) {
        reasons.push(`Student has ${overdueCount} overdue book(s) that must be returned first.`);
      }
      if (db.settings.blockOnUnpaidFines && unpaidTotal > 0) {
        reasons.push(`Student has ${formatRs(unpaidTotal)} in unpaid fines.`);
      }

      return {
        eligible: reasons.length === 0,
        activeCount: activeLoans.length,
        maxAllowed,
        overdueCount,
        unpaidTotal,
        reasons,
      };
    },
    [db.loans, db.settings, db.students, getStudentUnpaidTotal],
  );

  const previewReturn = useCallback(
    (loanId: string, condition: BookCondition): ReturnPreview => {
      const loan = db.loans.find((l) => l.id === loanId);
      const copy = loan ? db.copies.find((c) => c.id === loan.copyId) : undefined;
      const book = copy ? db.books.find((b) => b.id === copy.bookId) : undefined;
      if (!loan || !book) {
        return { lateDays: 0, lateAmount: 0, lateDetail: '—', damageAmount: 0, damageDetail: '—', totalAmount: 0 };
      }
      const lateDays = daysLateFrom(loan.dueDate);
      const lateAmount = Number((lateDays * db.settings.lateFinePerDay).toFixed(2));
      const lateDetail =
        lateDays > 0
          ? `${lateDays} late day(s) × ${formatRs(db.settings.lateFinePerDay)}/day`
          : 'Returned on time';

      let damageAmount = 0;
      let damageDetail = 'No damage';
      if (condition === 'damaged') {
        damageAmount = Number(((book.price * db.settings.damageFinePctDamaged) / 100).toFixed(2));
        damageDetail = `Damaged (${db.settings.damageFinePctDamaged}% of ${formatRs(book.price)})`;
      } else if (condition === 'torn') {
        damageAmount = Number(((book.price * db.settings.damageFinePctTorn) / 100).toFixed(2));
        damageDetail = `Torn (${db.settings.damageFinePctTorn}% of ${formatRs(book.price)})`;
      }

      return {
        lateDays,
        lateAmount,
        lateDetail,
        damageAmount,
        damageDetail,
        totalAmount: Number((lateAmount + damageAmount).toFixed(2)),
      };
    },
    [db.books, db.copies, db.loans, db.settings],
  );

  const saveBook: LibraryContextValue['saveBook'] = (payload) => {
    const denied = requireAdmin();
    if (denied) return denied;
    if (!payload.title.trim() || !payload.author.trim() || !payload.isbn.trim()) {
      return { ok: false, message: 'Title, author, and ISBN are required.' };
    }
    if (Number.isNaN(payload.price) || payload.price < 0) {
      return { ok: false, message: 'Enter a valid non-negative book price.' };
    }
    const dup = db.books.find(
      (b) => b.isbn.trim().toLowerCase() === payload.isbn.trim().toLowerCase() && b.id !== payload.id,
    );
    if (dup) {
      return { ok: false, message: `A book with ISBN ${payload.isbn.trim()} already exists.` };
    }

    if (payload.id) {
      persist((prev) => ({
        ...prev,
        books: prev.books.map((b) =>
          b.id === payload.id
            ? {
                ...b,
                title: payload.title.trim(),
                author: payload.author.trim(),
                isbn: payload.isbn.trim(),
                category: payload.category,
                publisher: payload.publisher.trim() || 'Unknown',
                edition: payload.edition.trim() || '1st Edition',
                price: payload.price,
                shelfLocation: payload.shelfLocation.trim() || 'General Shelf',
                description: payload.description.trim(),
              }
            : b,
        ),
        activityLogs: [
          makeLog('book_updated', `Updated book title '${payload.title.trim()}' (ISBN ${payload.isbn.trim()}).`, {
            bookId: payload.id,
          }),
          ...prev.activityLogs,
        ],
      }));
      notify('success', `Updated '${payload.title.trim()}'.`);
      return { ok: true, message: 'Book updated.' };
    }

    const qty = Math.min(Math.max(Math.floor(payload.initialCopies ?? 1), 1), 50);
    const newBookId = uid('bk');
    persist((prev) => {
      const addedCopies: BookCopy[] = [];
      let workingCopies = [...prev.copies];
      for (let i = 0; i < qty; i += 1) {
        const acc = nextAccessionNo(workingCopies);
        const cp: BookCopy = {
          id: uid('cp'),
          bookId: newBookId,
          accessionNo: acc,
          status: 'available',
          condition: 'good',
          acquiredAt: new Date().toISOString().slice(0, 10),
          notes: '',
        };
        addedCopies.push(cp);
        workingCopies.push(cp);
      }
      const newBook: Book = {
        id: newBookId,
        title: payload.title.trim(),
        author: payload.author.trim(),
        isbn: payload.isbn.trim(),
        category: payload.category,
        publisher: payload.publisher.trim() || 'Unknown',
        edition: payload.edition.trim() || '1st Edition',
        price: payload.price,
        shelfLocation: payload.shelfLocation.trim() || 'General Shelf',
        description: payload.description.trim(),
        isArchived: false,
        createdAt: new Date().toISOString(),
      };
      return {
        ...prev,
        books: [...prev.books, newBook],
        copies: [...prev.copies, ...addedCopies],
        activityLogs: [
          makeLog(
            'book_added',
            `Added '${newBook.title}' with ${qty} accessioned copy(ies): ${addedCopies.map((c) => c.accessionNo).join(', ')}.`,
            { bookId: newBookId },
          ),
          ...prev.activityLogs,
        ],
      };
    });
    notify('success', `Added '${payload.title.trim()}' with ${qty} physical copy(ies).`);
    return { ok: true, message: 'Book added.' };
  };

  const archiveBook = (bookId: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const book = db.books.find((b) => b.id === bookId);
    if (!book) return { ok: false, message: 'Book not found.' };
    const issued = db.copies.find((c) => c.bookId === bookId && c.status === 'issued');
    if (issued) {
      const msg = `Cannot archive '${book.title}' while copy ${issued.accessionNo} is currently issued.`;
      notify('error', msg);
      return { ok: false, message: msg };
    }
    persist((prev) => ({
      ...prev,
      books: prev.books.map((b) =>
        b.id === bookId ? { ...b, isArchived: true, archivedAt: new Date().toISOString() } : b,
      ),
      activityLogs: [
        makeLog('book_archived', `Archived '${book.title}' (historical records preserved).`, { bookId }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Archived '${book.title}'.`);
    return { ok: true, message: 'Book archived.' };
  };

  const addCopy = (bookId: string, accessionNo: string, shelfOverride: string, notes: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const acc = accessionNo.trim().toUpperCase();
    if (!acc) return { ok: false, message: 'Enter a unique accession number.' };
    if (db.copies.some((c) => c.accessionNo.toUpperCase() === acc)) {
      return { ok: false, message: `Accession number '${acc}' already exists.` };
    }
    const book = db.books.find((b) => b.id === bookId);
    if (!book) return { ok: false, message: 'Book title not found.' };

    const cp: BookCopy = {
      id: uid('cp'),
      bookId,
      accessionNo: acc,
      status: 'available',
      condition: 'good',
      shelfOverride: shelfOverride.trim() || undefined,
      acquiredAt: new Date().toISOString().slice(0, 10),
      notes: notes.trim(),
    };
    persist((prev) => ({
      ...prev,
      copies: [...prev.copies, cp],
      activityLogs: [
        makeLog('copy_added', `Added physical copy ${acc} for '${book.title}'.`, { bookId, copyId: cp.id }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Added copy ${acc}.`);
    return { ok: true, message: 'Copy added.' };
  };

  const markCopyRepaired = (copyId: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const cp = db.copies.find((c) => c.id === copyId);
    if (!cp || cp.status !== 'damaged') return { ok: false, message: 'Only damaged copies can be marked repaired.' };
    persist((prev) => ({
      ...prev,
      copies: prev.copies.map((c) =>
        c.id === copyId ? { ...c, status: 'available', condition: 'good' } : c,
      ),
      activityLogs: [
        makeLog('copy_updated', `Marked damaged copy ${cp.accessionNo} repaired and available.`, {
          bookId: cp.bookId,
          copyId: cp.id,
        }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Copy ${cp.accessionNo} is back in circulation.`);
    return { ok: true, message: 'Copy repaired.' };
  };

  const saveStudent: LibraryContextValue['saveStudent'] = (payload) => {
    const denied = requireAdmin();
    if (denied) return denied;
    const roll = payload.rollNumber.trim().toUpperCase();
    if (!roll || !payload.fullName.trim()) {
      return { ok: false, message: 'Roll number and full name are required.' };
    }
    const dup = db.students.find((s) => s.rollNumber.toUpperCase() === roll && s.id !== payload.id);
    if (dup) return { ok: false, message: `Roll number '${roll}' is already registered.` };
    const faculty = DEPT_TO_FACULTY[payload.department] ?? 'Faculty of Business and Information Technology';
    const now = new Date().toISOString();

    if (payload.id) {
      let updatedStudent: Student | undefined;
      persist((prev) => ({
        ...prev,
        students: prev.students.map((s) => {
          if (s.id === payload.id) {
            updatedStudent = {
              ...s,
              rollNumber: roll,
              fullName: payload.fullName.trim(),
              department: payload.department,
              faculty,
              semester: payload.semester,
              section: payload.section.trim().toUpperCase(),
              email: payload.email.trim().toLowerCase(),
              phone: payload.phone.trim(),
              updatedAt: now,
            };
            return updatedStudent;
          }
          return s;
        }),
        activityLogs: [
          makeLog('student_updated', `Updated student profile for ${payload.fullName.trim()} (${roll}).`, {
            student: updatedStudent,
          }),
          ...prev.activityLogs,
        ],
      }));
      notify('success', `Updated ${payload.fullName.trim()}.`);
      return { ok: true, message: 'Student updated.' };
    }

    const newSt: Student = {
      id: uid('st'),
      rollNumber: roll,
      fullName: payload.fullName.trim(),
      faculty,
      department: payload.department,
      semester: payload.semester,
      section: payload.section.trim().toUpperCase(),
      email: payload.email.trim().toLowerCase(),
      phone: payload.phone.trim(),
      isArchived: false,
      createdAt: now,
      updatedAt: now,
    };
    persist((prev) => ({
      ...prev,
      students: [...prev.students, newSt],
      activityLogs: [
        makeLog('student_added', `Registered ${newSt.fullName} (${newSt.rollNumber}, ${newSt.department} Sec ${newSt.section}).`, {
          student: newSt,
        }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Registered ${newSt.fullName}.`);
    return { ok: true, message: 'Student added.' };
  };

  const archiveStudent = (studentId: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const st = db.students.find((s) => s.id === studentId);
    if (!st) return { ok: false, message: 'Student not found.' };
    const hasActive = db.loans.some(
      (l) => l.studentId === studentId && (l.status === 'issued' || l.status === 'overdue'),
    );
    if (hasActive) {
      const msg = `Cannot archive ${st.fullName} while they hold active issued books.`;
      notify('error', msg);
      return { ok: false, message: msg };
    }
    persist((prev) => ({
      ...prev,
      students: prev.students.map((s) =>
        s.id === studentId ? { ...s, isArchived: true, updatedAt: new Date().toISOString() } : s,
      ),
      activityLogs: [
        makeLog('student_archived', `Archived student ${st.fullName} (${st.rollNumber}).`, { student: st }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Archived ${st.fullName}.`);
    return { ok: true, message: 'Student archived.' };
  };

  const issueBook = (studentId: string, copyId: string, notes: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const elig = checkEligibility(studentId);
    if (!elig.eligible) {
      const msg = elig.reasons.join(' ');
      notify('error', msg);
      return { ok: false, message: msg };
    }
    const st = db.students.find((s) => s.id === studentId);
    const cp = db.copies.find((c) => c.id === copyId);
    const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
    if (!st || !cp || !bk || cp.status !== 'available' || bk.isArchived) {
      return { ok: false, message: 'Selected copy is no longer available for issue.' };
    }
    const issuedAt = new Date();
    const dueDate = new Date(issuedAt.getTime() + db.settings.loanPeriodDays * 24 * 60 * 60 * 1000);
    const loan: Loan = {
      id: uid('ln'),
      copyId: cp.id,
      studentId: st.id,
      issuedByUserId: currentUser!.id,
      issuedByName: formatAdminLabel(currentUser),
      issuedAt: issuedAt.toISOString(),
      dueDate: dueDate.toISOString(),
      status: 'issued',
      notes: notes.trim(),
    };
    persist((prev) => ({
      ...prev,
      loans: [loan, ...prev.loans],
      copies: prev.copies.map((c) => (c.id === cp.id ? { ...c, status: 'issued' } : c)),
      activityLogs: [
        makeLog(
          'book_issued',
          `Issued '${bk.title}' (${cp.accessionNo}) to ${st.fullName} (${st.rollNumber}, ${st.department} Sec ${st.section}). Due ${formatDate(loan.dueDate)}.`,
          { student: st, bookId: bk.id, copyId: cp.id },
        ),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Issued '${bk.title}' (${cp.accessionNo}). Due ${formatDate(loan.dueDate)}.`);
    return { ok: true, message: 'Issued.' };
  };

  const returnBook = (loanId: string, condition: BookCondition, notes: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const loan = db.loans.find((l) => l.id === loanId);
    if (!loan || (loan.status !== 'issued' && loan.status !== 'overdue')) {
      return { ok: false, message: 'Loan is not active.' };
    }
    const st = db.students.find((s) => s.id === loan.studentId);
    const cp = db.copies.find((c) => c.id === loan.copyId);
    const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
    if (!st || !cp || !bk) return { ok: false, message: 'Associated records missing.' };

    const preview = previewReturn(loanId, condition);
    const nowIso = new Date().toISOString();
    const createdReceipts: string[] = [];

    persist((prev) => {
      let workingFines = [...prev.fines];
      const newLogs: ActivityLog[] = [];

      const pushFine = (fineType: FineType, amount: number, calculationDetail: string) => {
        const receiptNo = nextReceiptNo(workingFines);
        const fine: Fine = {
          id: uid('fn'),
          receiptNo,
          studentId: st.id,
          loanId: loan.id,
          bookId: bk.id,
          copyId: cp.id,
          fineType,
          amount,
          calculationDetail,
          status: 'unpaid',
          issuedAt: nowIso,
        };
        workingFines = [fine, ...workingFines];
        createdReceipts.push(receiptNo);
        newLogs.push(
          makeLog(
            'fine_created',
            `Fine ${receiptNo} (${fineType}) of ${formatRs(amount)} applied to ${st.fullName} — ${calculationDetail}.`,
            { student: st, bookId: bk.id, copyId: cp.id },
          ),
        );
      };

      if (preview.lateAmount > 0) pushFine('late', preview.lateAmount, preview.lateDetail);
      if (preview.damageAmount > 0) pushFine('damage', preview.damageAmount, preview.damageDetail);

      newLogs.push(
        makeLog(
          condition === 'good' ? 'book_returned' : 'book_damaged',
          `Returned '${bk.title}' (${cp.accessionNo}) from ${st.fullName} (${st.rollNumber}) in '${condition}' condition. Fines created: ${createdReceipts.length}.`,
          { student: st, bookId: bk.id, copyId: cp.id },
        ),
      );

      return {
        ...prev,
        loans: prev.loans.map((l) =>
          l.id === loanId
            ? {
                ...l,
                status: 'returned',
                returnedAt: nowIso,
                returnedToUserId: currentUser!.id,
                returnedToName: formatAdminLabel(currentUser),
                returnCondition: condition,
                notes: notes.trim() ? `${l.notes ? `${l.notes} | ` : ''}${notes.trim()}` : l.notes,
              }
            : l,
        ),
        copies: prev.copies.map((c) =>
          c.id === cp.id
            ? {
                ...c,
                condition,
                status: condition === 'good' ? 'available' : 'damaged',
              }
            : c,
        ),
        fines: workingFines,
        activityLogs: [...newLogs, ...prev.activityLogs],
      };
    });

    if (createdReceipts.length > 0) {
      notify('success', `Returned. Generated fine(s): ${createdReceipts.join(', ')}.`);
    } else {
      notify('success', 'Book returned on time in good condition.');
    }
    return { ok: true, message: 'Returned.' };
  };

  const markCopyLost = (copyId: string, reason: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    if (!reason.trim()) return { ok: false, message: 'Describe why the copy is being marked as lost.' };
    const cp = db.copies.find((c) => c.id === copyId);
    const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
    if (!cp || !bk || cp.status === 'lost' || cp.status === 'archived') {
      return { ok: false, message: 'Copy cannot be marked lost.' };
    }
    const activeLoan = db.loans.find(
      (l) => l.copyId === copyId && (l.status === 'issued' || l.status === 'overdue'),
    );
    const st = activeLoan ? db.students.find((s) => s.id === activeLoan.studentId) : undefined;
    const nowIso = new Date().toISOString();
    const lossRec: LossRecord = {
      id: uid('loss'),
      copyId: cp.id,
      loanId: activeLoan?.id,
      studentId: st?.id,
      reportedByName: formatAdminLabel(currentUser),
      reportedAt: nowIso,
      reason: reason.trim(),
      status: 'lost',
    };

    let createdReceipt = '';
    persist((prev) => {
      let workingFines = [...prev.fines];
      const newLogs: ActivityLog[] = [];
      if (st) {
        const lostAmount = Number((bk.price + prev.settings.lostProcessingCharge).toFixed(2));
        const detail = `Book price ${formatRs(bk.price)} + processing ${formatRs(prev.settings.lostProcessingCharge)}`;
        createdReceipt = nextReceiptNo(workingFines);
        workingFines = [
          {
            id: uid('fn'),
            receiptNo: createdReceipt,
            studentId: st.id,
            loanId: activeLoan?.id,
            lossRecordId: lossRec.id,
            bookId: bk.id,
            copyId: cp.id,
            fineType: 'lost',
            amount: lostAmount,
            calculationDetail: detail,
            status: 'unpaid',
            issuedAt: nowIso,
          },
          ...workingFines,
        ];
        newLogs.push(
          makeLog(
            'fine_created',
            `Replacement fine ${createdReceipt} (${formatRs(lostAmount)}) applied to ${st.fullName}.`,
            { student: st, bookId: bk.id, copyId: cp.id },
          ),
        );
      }
      newLogs.push(
        makeLog(
          'book_lost',
          `Marked '${bk.title}' (${cp.accessionNo}) as LOST${st ? ` (held by ${st.fullName}, ${st.rollNumber})` : ' (shelf inventory)'}. Reason: ${reason.trim()}`,
          { student: st, bookId: bk.id, copyId: cp.id },
        ),
      );
      return {
        ...prev,
        copies: prev.copies.map((c) => (c.id === cp.id ? { ...c, status: 'lost' } : c)),
        loans: activeLoan
          ? prev.loans.map((l) => (l.id === activeLoan.id ? { ...l, status: 'lost' } : l))
          : prev.loans,
        lossRecords: [lossRec, ...prev.lossRecords],
        fines: workingFines,
        activityLogs: [...newLogs, ...prev.activityLogs],
      };
    });

    notify(
      'success',
      createdReceipt
        ? `Copy marked LOST. Replacement fine ${createdReceipt} created.`
        : 'Shelf copy marked LOST.',
    );
    return { ok: true, message: 'Marked lost.' };
  };

  const recoverLostCopy = (
    lossId: string,
    condition: BookCondition,
    waiveUnpaidFine: boolean,
    notes: string,
  ): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const rec = db.lossRecords.find((r) => r.id === lossId);
    if (!rec || rec.status !== 'lost') return { ok: false, message: 'Loss record already recovered.' };
    const cp = db.copies.find((c) => c.id === rec.copyId);
    const bk = cp ? db.books.find((b) => b.id === cp.bookId) : undefined;
    const st = rec.studentId ? db.students.find((s) => s.id === rec.studentId) : undefined;
    if (!cp || !bk) return { ok: false, message: 'Book copy not found.' };

    const nowIso = new Date().toISOString();
    persist((prev) => {
      const newLogs: ActivityLog[] = [];
      const nextFines = prev.fines.map((f) => {
        if (waiveUnpaidFine && f.lossRecordId === lossId && f.status === 'unpaid') {
          newLogs.push(
            makeLog('fine_waived', `Auto-waived loss fine ${f.receiptNo} upon recovery of ${cp.accessionNo}.`, {
              student: st,
              bookId: bk.id,
              copyId: cp.id,
            }),
          );
          return {
            ...f,
            status: 'waived' as const,
            waivedAt: nowIso,
            waiveReason: 'Auto-waived on book recovery.',
            handledByName: formatAdminLabel(currentUser),
          };
        }
        return f;
      });
      newLogs.push(
        makeLog(
          'book_recovered',
          `Recovered lost copy '${bk.title}' (${cp.accessionNo}) in '${condition}' condition.`,
          { student: st, bookId: bk.id, copyId: cp.id },
        ),
      );
      return {
        ...prev,
        lossRecords: prev.lossRecords.map((r) =>
          r.id === lossId
            ? {
                ...r,
                status: 'recovered',
                recoveredAt: nowIso,
                recoveredByName: formatAdminLabel(currentUser),
                recoveredCondition: condition,
                recoveryNotes: notes.trim(),
              }
            : r,
        ),
        copies: prev.copies.map((c) =>
          c.id === cp.id
            ? { ...c, condition, status: condition === 'good' ? 'available' : 'damaged' }
            : c,
        ),
        loans: rec.loanId
          ? prev.loans.map((l) =>
              l.id === rec.loanId && l.status === 'lost'
                ? {
                    ...l,
                    status: 'returned',
                    returnedAt: nowIso,
                    returnedToUserId: currentUser!.id,
                    returnedToName: formatAdminLabel(currentUser),
                    returnCondition: condition,
                  }
                : l,
            )
          : prev.loans,
        fines: nextFines,
        activityLogs: [...newLogs, ...prev.activityLogs],
      };
    });

    notify('success', `Recovered ${cp.accessionNo} back into inventory.`);
    return { ok: true, message: 'Recovered.' };
  };

  const payFine = (fineId: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    const fine = db.fines.find((f) => f.id === fineId);
    if (!fine || fine.status !== 'unpaid') return { ok: false, message: 'Fine is not unpaid.' };
    const st = db.students.find((s) => s.id === fine.studentId);
    const nowIso = new Date().toISOString();
    persist((prev) => ({
      ...prev,
      fines: prev.fines.map((f) =>
        f.id === fineId
          ? { ...f, status: 'paid', paidAt: nowIso, handledByName: formatAdminLabel(currentUser) }
          : f,
      ),
      activityLogs: [
        makeLog('fine_paid', `Collected ${formatRs(fine.amount)} for receipt ${fine.receiptNo} (${fine.fineType}).`, {
          student: st,
          bookId: fine.bookId,
          copyId: fine.copyId,
        }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Payment recorded for ${fine.receiptNo}.`);
    return { ok: true, message: 'Paid.' };
  };

  const waiveFine = (fineId: string, reason: string): ActionOutcome => {
    const denied = requireAdmin();
    if (denied) return denied;
    if (!reason.trim()) return { ok: false, message: 'Provide a reason for waiving this fine.' };
    const fine = db.fines.find((f) => f.id === fineId);
    if (!fine || fine.status !== 'unpaid') return { ok: false, message: 'Fine is not unpaid.' };
    const st = db.students.find((s) => s.id === fine.studentId);
    const nowIso = new Date().toISOString();
    persist((prev) => ({
      ...prev,
      fines: prev.fines.map((f) =>
        f.id === fineId
          ? {
              ...f,
              status: 'waived',
              waivedAt: nowIso,
              waiveReason: reason.trim(),
              handledByName: formatAdminLabel(currentUser),
            }
          : f,
      ),
      activityLogs: [
        makeLog('fine_waived', `Waived ${formatRs(fine.amount)} for ${fine.receiptNo}. Reason: ${reason.trim()}`, {
          student: st,
          bookId: fine.bookId,
          copyId: fine.copyId,
        }),
        ...prev.activityLogs,
      ],
    }));
    notify('success', `Waived fine ${fine.receiptNo}.`);
    return { ok: true, message: 'Waived.' };
  };

  const updateSettings: LibraryContextValue['updateSettings'] = (next) => {
    const denied = requireAdmin();
    if (denied) return denied;
    if (next.loanPeriodDays < 1 || next.maxBooksPerStudent < 1) {
      return { ok: false, message: 'Loan period and max books must be at least 1.' };
    }
    if (next.damageFinePctDamaged < 0 || next.damageFinePctDamaged > 100 || next.damageFinePctTorn < 0 || next.damageFinePctTorn > 100) {
      return { ok: false, message: 'Damage fine percentages must be between 0% and 100%.' };
    }
    const nowIso = new Date().toISOString();
    persist((prev) => ({
      ...prev,
      settings: {
        ...next,
        updatedAt: nowIso,
        updatedByName: formatAdminLabel(currentUser),
      },
      activityLogs: [
        makeLog(
          'settings_updated',
          `Updated lending rules: ${next.loanPeriodDays}d loan, max ${next.maxBooksPerStudent} books, ${formatRs(next.lateFinePerDay)}/day late, ${next.damageFinePctDamaged}%/${next.damageFinePctTorn}% damage, ${formatRs(next.lostProcessingCharge)} lost fee.`,
        ),
        ...prev.activityLogs,
      ],
    }));
    notify('success', 'Business rules saved and active immediately.');
    return { ok: true, message: 'Settings updated.' };
  };

  const value: LibraryContextValue = {
    ready,
    db,
    currentUser,
    currentStudent,
    isAdmin,
    darkMode,
    toast,
    clearToast: () => setToast(null),
    toggleDarkMode: () => setDarkMode((d) => !d),
    signup,
    login,
    logout,
    resetDemoData,
    getStudentUnpaidTotal,
    checkEligibility,
    previewReturn,
    saveBook,
    archiveBook,
    addCopy,
    markCopyRepaired,
    saveStudent,
    archiveStudent,
    issueBook,
    returnBook,
    markCopyLost,
    recoverLostCopy,
    payFine,
    waiveFine,
    updateSettings,
  };

  return <LibraryContext.Provider value={value}>{children}</LibraryContext.Provider>;
}

export function useLibrary(): LibraryContextValue {
  const ctx = useContext(LibraryContext);
  if (!ctx) throw new Error('useLibrary must be used inside LibraryProvider');
  return ctx;
}
