export type UserRole = 'admin' | 'student';
export type CopyStatus = 'available' | 'issued' | 'lost' | 'damaged' | 'archived';
export type BookCondition = 'good' | 'damaged' | 'torn';
export type LoanStatus = 'issued' | 'returned' | 'overdue' | 'lost';
export type LossStatus = 'lost' | 'recovered';
export type FineType = 'late' | 'damage' | 'lost';
export type FineStatus = 'unpaid' | 'paid' | 'waived';

export type ActivityAction =
  | 'book_added'
  | 'book_updated'
  | 'book_archived'
  | 'copy_added'
  | 'copy_updated'
  | 'book_issued'
  | 'book_returned'
  | 'book_damaged'
  | 'book_lost'
  | 'book_recovered'
  | 'fine_created'
  | 'fine_paid'
  | 'fine_waived'
  | 'student_added'
  | 'student_updated'
  | 'student_archived'
  | 'settings_updated';

export interface UserAccount {
  id: string;
  username: string;
  fullName: string;
  role: UserRole;
  email?: string;
  studentId?: string;
  isActive: boolean;
}

export interface Student {
  id: string;
  rollNumber: string;
  fullName: string;
  faculty: string;
  department: string;
  semester: number | null;
  section: string;
  email: string;
  phone: string;
  isArchived: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface Book {
  id: string;
  title: string;
  author: string;
  isbn: string;
  category: string;
  publisher: string;
  edition: string;
  price: number;
  shelfLocation: string;
  description: string;
  isArchived: boolean;
  archivedAt?: string;
  createdAt: string;
}

export interface BookCopy {
  id: string;
  bookId: string;
  accessionNo: string;
  status: CopyStatus;
  condition: BookCondition;
  shelfOverride?: string;
  acquiredAt: string;
  notes: string;
}

export interface Loan {
  id: string;
  copyId: string;
  studentId: string;
  issuedByUserId: string;
  issuedByName: string;
  returnedToUserId?: string;
  returnedToName?: string;
  issuedAt: string;
  dueDate: string;
  returnedAt?: string;
  status: LoanStatus;
  returnCondition?: BookCondition;
  notes: string;
}

export interface LossRecord {
  id: string;
  copyId: string;
  loanId?: string;
  studentId?: string;
  reportedByName: string;
  reportedAt: string;
  reason: string;
  status: LossStatus;
  recoveredAt?: string;
  recoveredByName?: string;
  recoveredCondition?: BookCondition;
  recoveryNotes?: string;
}

export interface Fine {
  id: string;
  receiptNo: string;
  studentId: string;
  loanId?: string;
  lossRecordId?: string;
  bookId?: string;
  copyId?: string;
  fineType: FineType;
  amount: number;
  calculationDetail: string;
  status: FineStatus;
  issuedAt: string;
  paidAt?: string;
  waivedAt?: string;
  waiveReason?: string;
  handledByName?: string;
}

export interface ActivityLog {
  id: string;
  action: ActivityAction;
  actorName: string;
  studentId?: string;
  bookId?: string;
  copyId?: string;
  department?: string;
  section?: string;
  summary: string;
  createdAt: string;
}

export interface LibrarySettings {
  loanPeriodDays: number;
  maxBooksPerStudent: number;
  lateFinePerDay: number;
  damageFinePctDamaged: number;
  damageFinePctTorn: number;
  lostProcessingCharge: number;
  blockOnOverdue: boolean;
  blockOnUnpaidFines: boolean;
  updatedAt: string;
  updatedByName: string;
}

export interface LibraryDatabase {
  users: UserAccount[];
  students: Student[];
  books: Book[];
  copies: BookCopy[];
  loans: Loan[];
  lossRecords: LossRecord[];
  fines: Fine[];
  activityLogs: ActivityLog[];
  settings: LibrarySettings;
}

export type AppView =
  | 'dashboard'
  | 'my-library'
  | 'books'
  | 'students'
  | 'student-profile'
  | 'issue'
  | 'returns'
  | 'lost'
  | 'fines'
  | 'activity'
  | 'reports'
  | 'settings';
