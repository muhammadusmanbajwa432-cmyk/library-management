import { DEPT_TO_FACULTY } from './constants';
import { PDF_STUDENT_ROSTER } from './roster';
import type {
  ActivityLog,
  Book,
  BookCopy,
  Fine,
  LibraryDatabase,
  Loan,
  LossRecord,
  Student,
  UserAccount,
} from '../types/library';

function daysAgoIso(days: number, hour = 10, minute = 30): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  d.setHours(hour, minute, 0, 0);
  return d.toISOString();
}

export async function buildSeedDatabase(): Promise<LibraryDatabase> {
  const nowIso = new Date().toISOString();

  const studentSpecs: Array<[string, string, string, number, string, string, string]> = [
    ['PTUT-SET-23-001', 'Usman Ali', 'Software Engineering Technology', 5, 'A', '', '0300-4123001'],
    ['PTUT-AET-23-014', 'Ayesha Khan', 'Artificial Intelligence Engineering Technology', 5, 'A', '', '0301-4123014'],
    ['PTUT-EET-22-008', 'Bilal Ahmed', 'Electrical Engineering Technology', 7, 'B', '', '0321-4123008'],
    ['PTUT-ISE-24-004', 'Fatima Noor', 'Information Security Engineering Technology', 3, 'A', 'fatima.noor@ptut.edu.pk', '0333-4123004'],
    ['PTUT-MET-22-019', 'Hamza Raza', 'Mechanical Engineering Technology', 6, 'B', 'hamza.raza@ptut.edu.pk', '0302-4123019'],
    ['PTUT-CET-23-011', 'Zainab Malik', 'Civil Engineering Technology', 4, 'A', 'zainab.malik@ptut.edu.pk', '0312-4123011'],
    ['PTUT-AUT-24-007', 'Saad Hussain', 'Automotive Engineering Technology', 2, 'C', 'saad.hussain@ptut.edu.pk', '0345-4123007'],
    ['PTUT-ARC-23-003', 'Hira Siddiqui', 'Architecture Technology', 5, 'A', 'hira.siddiqui@ptut.edu.pk', '0304-4123003'],
    ['PTUT-FDT-24-012', 'Mariam Tariq', 'Fashion Design Technology', 3, 'B', 'mariam.tariq@ptut.edu.pk', '0322-4123012'],
    ['PTUT-GET-22-005', 'Salman Qureshi', 'Garment Engineering Technology', 7, 'A', 'salman.qureshi@ptut.edu.pk', '0331-4123005'],
    ['PTUT-BIT-23-022', 'Noor Fatima', 'BBIT', 4, 'B', 'noor.fatima@ptut.edu.pk', '0306-4123022'],
    ['PTUT-PPG-24-009', 'Omar Farooq', 'Printing, Packaging & Graphics Engineering Technology', 2, 'A', 'omar.farooq@ptut.edu.pk', '0315-4123009'],
    ['PTUT-SET-24-016', 'Amina Javed', 'Software Engineering Technology', 3, 'B', 'amina.javed@ptut.edu.pk', '0308-4123016'],
    ['PTUT-EET-23-025', 'Hassan Sheikh', 'Electrical Engineering Technology', 5, 'C', 'hassan.sheikh@ptut.edu.pk', '0324-4123025'],
  ];

  const students: Student[] = studentSpecs.map(([roll, name, dept, sem, sec, email, phone], idx) => ({
    id: `st-${idx + 1}`,
    rollNumber: roll,
    fullName: name,
    faculty: DEPT_TO_FACULTY[dept] ?? 'Faculty of Business and Information Technology',
    department: dept,
    semester: sem,
    section: sec,
    email,
    phone,
    isArchived: false,
    createdAt: daysAgoIso(180 - idx * 3),
    updatedAt: daysAgoIso(30),
  }));

  const existingRolls = new Set(students.map((s) => s.rollNumber.toUpperCase()));
  PDF_STUDENT_ROSTER.forEach((entry, idx) => {
    const normRoll = entry.rollNumber.trim().toUpperCase();
    if (existingRolls.has(normRoll)) return;
    existingRolls.add(normRoll);
    students.push({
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

  // No default login accounts are created; admins register individually via Sign Up.
  const users: UserAccount[] = [];

  const bookSpecs: Array<[string, string, string, string, string, string, number, string, number]> = [
    ['Clean Code', 'Robert C. Martin', '978-0132350884', 'Software Engineering', 'Prentice Hall', '1st Edition', 3200, 'Block A · Rack 1 · Row 2', 3],
    ['Introduction to Algorithms', 'Thomas H. Cormen', '978-0262046305', 'Computer Science & AI', 'MIT Press', '4th Edition', 4800, 'Block A · Rack 1 · Row 3', 3],
    ['Artificial Intelligence: A Modern Approach', 'Stuart Russell', '978-0134610993', 'Computer Science & AI', 'Pearson', '4th Edition', 4500, 'Block A · Rack 2 · Row 1', 3],
    ['Software Engineering', 'Ian Sommerville', '978-0133943030', 'Software Engineering', 'Pearson', '10th Edition', 3600, 'Block A · Rack 2 · Row 2', 3],
    ['Cryptography and Network Security', 'William Stallings', '978-0134444284', 'Information Security', 'Pearson', '7th Edition', 3900, 'Block A · Rack 3 · Row 1', 2],
    ['Electric Machinery Fundamentals', 'Stephen J. Chapman', '978-0073529547', 'Electrical Engineering', 'McGraw-Hill', '5th Edition', 4200, 'Block B · Rack 1 · Row 1', 3],
    ['Power System Analysis', 'John J. Grainger', '978-0070612938', 'Electrical Engineering', 'McGraw-Hill', '2nd Edition', 3800, 'Block B · Rack 1 · Row 2', 2],
    ["Shigley's Mechanical Engineering Design", 'Richard G. Budynas', '978-0073398204', 'Mechanical & Automotive', 'McGraw-Hill', '11th Edition', 5100, 'Block B · Rack 2 · Row 1', 3],
    ['Internal Combustion Engine Fundamentals', 'John B. Heywood', '978-1260116106', 'Mechanical & Automotive', 'McGraw-Hill', '2nd Edition', 4600, 'Block B · Rack 2 · Row 3', 2],
    ['Structural Analysis', 'Russell C. Hibbeler', '978-0134610672', 'Civil & Architecture', 'Pearson', '10th Edition', 4100, 'Block C · Rack 1 · Row 1', 3],
    ['Architecture: Form, Space, and Order', 'Francis D. K. Ching', '978-1118745083', 'Civil & Architecture', 'Wiley', '4th Edition', 3700, 'Block C · Rack 1 · Row 3', 2],
    ['Fashion Design: Process, Innovation and Practice', 'Kathryn McKelvey', '978-0470655771', 'Textile & Fashion', 'Wiley', '2nd Edition', 2900, 'Block C · Rack 2 · Row 2', 2],
    ['Apparel Manufacturing Technology', 'T. Karthik', '978-1498763752', 'Textile & Fashion', 'CRC Press', '1st Edition', 3400, 'Block C · Rack 2 · Row 3', 2],
    ['Database System Concepts', 'Abraham Silberschatz', '978-0078022159', 'Software Engineering', 'McGraw-Hill', '7th Edition', 4300, 'Block A · Rack 3 · Row 2', 3],
    ['Business Information Systems', 'Paul Bocij', '978-1292220970', 'Business & Management', 'Pearson', '6th Edition', 3100, 'Block D · Rack 1 · Row 1', 2],
    ['Advanced Engineering Mathematics', 'Erwin Kreyszig', '978-0470458365', 'Mathematics & Sciences', 'Wiley', '10th Edition', 3950, 'Block D · Rack 2 · Row 1', 4],
  ];

  const books: Book[] = [];
  const copies: BookCopy[] = [];
  let accCounter = 101;

  bookSpecs.forEach(([title, author, isbn, category, publisher, edition, price, shelf, qty], bIdx) => {
    const bookId = `bk-${bIdx + 1}`;
    books.push({
      id: bookId,
      title,
      author,
      isbn,
      category,
      publisher,
      edition,
      price,
      shelfLocation: shelf,
      description: `Recommended PTUT reference textbook for ${category}.`,
      isArchived: false,
      createdAt: daysAgoIso(240 - bIdx * 5),
    });

    for (let i = 0; i < qty; i += 1) {
      copies.push({
        id: `cp-${accCounter}`,
        bookId,
        accessionNo: `ACC-2026-${String(accCounter).padStart(5, '0')}`,
        status: 'available',
        condition: 'good',
        acquiredAt: `2025-09-${String(10 + (accCounter % 18)).padStart(2, '0')}`,
        notes: '',
      });
      accCounter += 1;
    }
  });

  // Assign statuses matching realistic PTUT lending history
  copies[0].status = 'issued'; // Clean Code -> Usman Ali
  copies[9].status = 'issued'; // Software Engineering -> Usman Ali
  copies[6].status = 'issued'; // AI Modern Approach -> Ayesha Khan (overdue)
  copies[19].status = 'issued'; // Shigley's -> Hamza Raza
  copies[14].status = 'issued'; // Electric Machinery -> Hassan Sheikh (overdue)
  copies[22].status = 'damaged'; // IC Engine -> Saad Hussain (returned damaged)
  copies[22].condition = 'damaged';
  copies[22].notes = 'Water stains on chapters 4–5.';
  copies[24].status = 'lost'; // Structural Analysis -> Zainab Malik

  const loans: Loan[] = [
    {
      id: 'ln-1',
      copyId: copies[0].id,
      studentId: 'st-1',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      issuedAt: daysAgoIso(5),
      dueDate: daysAgoIso(-9),
      status: 'issued',
      notes: '',
    },
    {
      id: 'ln-2',
      copyId: copies[9].id,
      studentId: 'st-1',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      issuedAt: daysAgoIso(3),
      dueDate: daysAgoIso(-11),
      status: 'issued',
      notes: '',
    },
    {
      id: 'ln-3',
      copyId: copies[6].id,
      studentId: 'st-2',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      issuedAt: daysAgoIso(18),
      dueDate: daysAgoIso(4),
      status: 'overdue',
      notes: 'Reminder email queued.',
    },
    {
      id: 'ln-4',
      copyId: copies[19].id,
      studentId: 'st-5',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      issuedAt: daysAgoIso(8),
      dueDate: daysAgoIso(-6),
      status: 'issued',
      notes: '',
    },
    {
      id: 'ln-5',
      copyId: copies[14].id,
      studentId: 'st-14',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      issuedAt: daysAgoIso(21),
      dueDate: daysAgoIso(7),
      status: 'overdue',
      notes: '',
    },
    {
      id: 'ln-6',
      copyId: copies[17].id,
      studentId: 'st-3',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      returnedToUserId: '',
      returnedToName: 'Legacy Import',
      issuedAt: daysAgoIso(28),
      dueDate: daysAgoIso(14),
      returnedAt: daysAgoIso(16),
      status: 'returned',
      returnCondition: 'good',
      notes: '',
    },
    {
      id: 'ln-7',
      copyId: copies[12].id,
      studentId: 'st-4',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      returnedToUserId: '',
      returnedToName: 'Legacy Import',
      issuedAt: daysAgoIso(30),
      dueDate: daysAgoIso(16),
      returnedAt: daysAgoIso(11),
      status: 'returned',
      returnCondition: 'good',
      notes: '',
    },
    {
      id: 'ln-8',
      copyId: copies[22].id,
      studentId: 'st-7',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      returnedToUserId: '',
      returnedToName: 'Legacy Import',
      issuedAt: daysAgoIso(24),
      dueDate: daysAgoIso(10),
      returnedAt: daysAgoIso(10),
      status: 'returned',
      returnCondition: 'damaged',
      notes: 'Water stains on chapters 4–5.',
    },
    {
      id: 'ln-9',
      copyId: copies[24].id,
      studentId: 'st-6',
      issuedByUserId: '',
      issuedByName: 'Legacy Import',
      issuedAt: daysAgoIso(40),
      dueDate: daysAgoIso(26),
      status: 'lost',
      notes: 'Reported lost during site survey commute.',
    },
  ];

  const lossRecords: LossRecord[] = [
    {
      id: 'loss-1',
      copyId: copies[24].id,
      loanId: 'ln-9',
      studentId: 'st-6',
      reportedByName: 'Legacy Import',
      reportedAt: daysAgoIso(12),
      reason: 'Misplaced during site survey commute between Township and Main Campus.',
      status: 'lost',
    },
  ];

  const fines: Fine[] = [
    {
      id: 'fn-1',
      receiptNo: 'RCPT-2026-0001',
      studentId: 'st-4',
      loanId: 'ln-7',
      bookId: copies[12].bookId,
      copyId: copies[12].id,
      fineType: 'late',
      amount: 50,
      calculationDetail: '5 late day(s) × Rs. 10.00/day',
      status: 'paid',
      issuedAt: daysAgoIso(11),
      paidAt: daysAgoIso(10),
      handledByName: 'Legacy Import',
    },
    {
      id: 'fn-2',
      receiptNo: 'RCPT-2026-0002',
      studentId: 'st-7',
      loanId: 'ln-8',
      bookId: copies[22].bookId,
      copyId: copies[22].id,
      fineType: 'damage',
      amount: 1150,
      calculationDetail: 'Damaged (25% of Rs. 4,600.00)',
      status: 'unpaid',
      issuedAt: daysAgoIso(10),
    },
    {
      id: 'fn-3',
      receiptNo: 'RCPT-2026-0003',
      studentId: 'st-6',
      loanId: 'ln-9',
      lossRecordId: 'loss-1',
      bookId: copies[24].bookId,
      copyId: copies[24].id,
      fineType: 'lost',
      amount: 4600,
      calculationDetail: 'Book price Rs. 4,100.00 + processing Rs. 500.00',
      status: 'unpaid',
      issuedAt: daysAgoIso(12),
    },
    {
      id: 'fn-4',
      receiptNo: 'RCPT-2026-0004',
      studentId: 'st-2',
      loanId: 'ln-3',
      bookId: copies[6].bookId,
      copyId: copies[6].id,
      fineType: 'late',
      amount: 40,
      calculationDetail: '4 late day(s) × Rs. 10.00/day (interim overdue notice)',
      status: 'unpaid',
      issuedAt: daysAgoIso(1),
    },
    {
      id: 'fn-5',
      receiptNo: 'RCPT-2026-0005',
      studentId: 'st-3',
      bookId: copies[17].bookId,
      copyId: copies[17].id,
      fineType: 'late',
      amount: 20,
      calculationDetail: '2 late day(s) × Rs. 10.00/day',
      status: 'waived',
      issuedAt: daysAgoIso(20),
      waivedAt: daysAgoIso(19),
      waiveReason: 'Approved medical leave certificate submitted to library office.',
      handledByName: 'Legacy Import',
    },
  ];

  const activityLogs: ActivityLog[] = [
    {
      id: 'act-1',
      action: 'book_issued',
      actorName: 'Legacy Import',
      studentId: 'st-1',
      bookId: copies[0].bookId,
      copyId: copies[0].id,
      department: students[0].department,
      section: students[0].section,
      summary: "Issued 'Clean Code' (ACC-2026-00101) to Usman Ali (PTUT-SET-23-001, Sec A).",
      createdAt: daysAgoIso(5),
    },
    {
      id: 'act-2',
      action: 'book_issued',
      actorName: 'Legacy Import',
      studentId: 'st-1',
      bookId: copies[9].bookId,
      copyId: copies[9].id,
      department: students[0].department,
      section: students[0].section,
      summary: "Issued 'Software Engineering' (ACC-2026-00110) to Usman Ali (PTUT-SET-23-001, Sec A).",
      createdAt: daysAgoIso(3),
    },
    {
      id: 'act-3',
      action: 'book_damaged',
      actorName: 'Legacy Import',
      studentId: 'st-7',
      bookId: copies[22].bookId,
      copyId: copies[22].id,
      department: students[6].department,
      section: students[6].section,
      summary:
        "Returned 'Internal Combustion Engine Fundamentals' (ACC-2026-00123) in damaged condition. Fine RCPT-2026-0002 applied.",
      createdAt: daysAgoIso(10),
    },
    {
      id: 'act-4',
      action: 'fine_paid',
      actorName: 'Legacy Import',
      studentId: 'st-4',
      department: students[3].department,
      section: students[3].section,
      summary: 'Collected Rs. 50.00 for late return receipt RCPT-2026-0001 from Fatima Noor.',
      createdAt: daysAgoIso(10, 14, 15),
    },
    {
      id: 'act-5',
      action: 'book_lost',
      actorName: 'Legacy Import',
      studentId: 'st-6',
      bookId: copies[24].bookId,
      copyId: copies[24].id,
      department: students[5].department,
      section: students[5].section,
      summary:
        "Marked 'Structural Analysis' (ACC-2026-00125) as LOST (Zainab Malik, PTUT-CET-23-011). Fine RCPT-2026-0003 created.",
      createdAt: daysAgoIso(12),
    },
    {
      id: 'act-6',
      action: 'fine_waived',
      actorName: 'Legacy Import',
      studentId: 'st-3',
      department: students[2].department,
      section: students[2].section,
      summary: 'Waived Rs. 20.00 on receipt RCPT-2026-0005 for Bilal Ahmed (approved medical leave).',
      createdAt: daysAgoIso(19),
    },
  ];

  return {
    users,
    students,
    books,
    copies,
    loans,
    lossRecords,
    fines,
    activityLogs,
    settings: {
      loanPeriodDays: 14,
      maxBooksPerStudent: 3,
      lateFinePerDay: 10,
      damageFinePctDamaged: 25,
      damageFinePctTorn: 50,
      lostProcessingCharge: 500,
      blockOnOverdue: true,
      blockOnUnpaidFines: true,
      updatedAt: nowIso,
      updatedByName: 'Legacy Import',
    },
  };
}
