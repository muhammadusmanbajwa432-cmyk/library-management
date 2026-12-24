"""Idempotent realistic PTUT Lahore sample data seeder."""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlmodel import Session, delete, func, select

from ptut_library.constants import DEPT_TO_FACULTY
from ptut_library.database import ensure_default_settings, get_session
from ptut_library.roster_data import PDF_STUDENT_ROSTER
from ptut_library.models import (
    ActivityAction,
    ActivityLog,
    AuthSession,
    Book,
    BookCondition,
    BookCopy,
    CopyStatus,
    Fine,
    FineStatus,
    FineType,
    LibrarySettings,
    Loan,
    LoanStatus,
    LossRecord,
    LossStatus,
    Student,
    User,
)

RESETTABLE_SETTINGS = (
    "loan_period_days",
    "max_books_per_student",
    "late_fine_per_day",
    "damage_fine_pct_damaged",
    "damage_fine_pct_torn",
    "lost_processing_charge",
    "block_on_overdue",
    "block_on_unpaid_fines",
    "updated_at",
    "updated_by_user_id",
)

# Legacy default login identifiers removed permanently (no default accounts allowed)
LEGACY_DEFAULT_EMAILS = (
    "librarian@ptut.edu.pk",
    "usman.ali@ptut.edu.pk",
    "ayesha.khan@ptut.edu.pk",
    "bilal.ahmed@ptut.edu.pk",
)


def _dt_days_ago(days: int, hour: int = 10, minute: int = 30) -> datetime:
    base = datetime.now(timezone.utc) - timedelta(days=days)
    return base.replace(hour=hour, minute=minute, second=0, microsecond=0)


def remove_default_accounts() -> int:
    """Safely remove legacy default login accounts without deleting transaction history."""
    removed = 0
    with get_session() as session:
        legacy_users = session.exec(
            select(User).where(
                func.lower(User.email).in_(LEGACY_DEFAULT_EMAILS)
                | func.lower(User.username).in_(LEGACY_DEFAULT_EMAILS)
            )
        ).all()
        if not legacy_users:
            return 0
        legacy_ids = {u.id for u in legacy_users if u.id is not None}
        if legacy_ids:
            session.exec(delete(AuthSession).where(AuthSession.user_id.in_(legacy_ids)))
            for st in session.exec(select(Student).where(Student.user_id.in_(legacy_ids))).all():
                st.user_id = None
                session.add(st)
            for ln in session.exec(select(Loan).where(Loan.issued_by_user_id.in_(legacy_ids))).all():
                ln.issued_by_user_id = None
                session.add(ln)
            for ln in session.exec(select(Loan).where(Loan.returned_to_user_id.in_(legacy_ids))).all():
                ln.returned_to_user_id = None
                session.add(ln)
            for rec in session.exec(select(LossRecord).where(LossRecord.reported_by_user_id.in_(legacy_ids))).all():
                rec.reported_by_user_id = None
                session.add(rec)
            for rec in session.exec(select(LossRecord).where(LossRecord.recovered_by_user_id.in_(legacy_ids))).all():
                rec.recovered_by_user_id = None
                session.add(rec)
            for fn in session.exec(select(Fine).where(Fine.handled_by_user_id.in_(legacy_ids))).all():
                fn.handled_by_user_id = None
                session.add(fn)
            for lg in session.exec(select(ActivityLog).where(ActivityLog.actor_user_id.in_(legacy_ids))).all():
                lg.actor_user_id = None
                session.add(lg)
            for cfg in session.exec(select(LibrarySettings).where(LibrarySettings.updated_by_user_id.in_(legacy_ids))).all():
                cfg.updated_by_user_id = None
                session.add(cfg)
            session.flush()
        for u in legacy_users:
            session.delete(u)
            removed += 1
        session.commit()
    return removed


def _add_sample_records(session: Session) -> None:
    """Add sample books, copies, students, loans, and fines (the caller commits)."""
    # 1. Students across PTUT departments (no default login accounts created)
    student_specs = [
        ("PTUT-SET-23-001", "Usman Ali", "Software Engineering Technology", 5, "A", "", "0300-4123001"),
        ("PTUT-AET-23-014", "Ayesha Khan", "Artificial Intelligence Engineering Technology", 5, "A", "", "0301-4123014"),
        ("PTUT-EET-22-008", "Bilal Ahmed", "Electrical Engineering Technology", 7, "B", "", "0321-4123008"),
        ("PTUT-ISE-24-004", "Fatima Noor", "Information Security Engineering Technology", 3, "A", "", "0333-4123004"),
        ("PTUT-MET-22-019", "Hamza Raza", "Mechanical Engineering Technology", 6, "B", "", "0302-4123019"),
        ("PTUT-CET-23-011", "Zainab Malik", "Civil Engineering Technology", 4, "A", "", "0312-4123011"),
        ("PTUT-AUT-24-007", "Saad Hussain", "Automotive Engineering Technology", 2, "C", "", "0345-4123007"),
        ("PTUT-ARC-23-003", "Hira Siddiqui", "Architecture Technology", 5, "A", "", "0304-4123003"),
        ("PTUT-FDT-24-012", "Mariam Tariq", "Fashion Design Technology", 3, "B", "", "0322-4123012"),
        ("PTUT-GET-22-005", "Salman Qureshi", "Garment Engineering Technology", 7, "A", "", "0331-4123005"),
        ("PTUT-BIT-23-022", "Noor Fatima", "BBIT", 4, "B", "", "0306-4123022"),
        ("PTUT-PPG-24-009", "Omar Farooq", "Printing, Packaging & Graphics Engineering Technology", 2, "A", "", "0315-4123009"),
        ("PTUT-SET-24-016", "Amina Javed", "Software Engineering Technology", 3, "B", "", "0308-4123016"),
        ("PTUT-EET-23-025", "Hassan Sheikh", "Electrical Engineering Technology", 5, "C", "", "0324-4123025"),
    ]
    students: list[Student] = []
    for roll, name, dept, sem, sec, email, phone in student_specs:
        st = Student(
            user_id=None,
            roll_number=roll,
            full_name=name,
            faculty=DEPT_TO_FACULTY[dept],
            department=dept,
            semester=sem,
            section=sec,
            email=email,
            phone=phone,
        )
        session.add(st)
        students.append(st)
    session.flush()

    # 2. Books & physical copies
    book_specs = [
        ("Clean Code", "Robert C. Martin", "978-0132350884", "Software Engineering", "Prentice Hall", "1st Edition", "3200.00", "Block A · Rack 1 · Row 2", 3),
        ("Introduction to Algorithms", "Thomas H. Cormen", "978-0262046305", "Computer Science & AI", "MIT Press", "4th Edition", "4800.00", "Block A · Rack 1 · Row 3", 3),
        ("Artificial Intelligence: A Modern Approach", "Stuart Russell", "978-0134610993", "Computer Science & AI", "Pearson", "4th Edition", "4500.00", "Block A · Rack 2 · Row 1", 3),
        ("Software Engineering", "Ian Sommerville", "978-0133943030", "Software Engineering", "Pearson", "10th Edition", "3600.00", "Block A · Rack 2 · Row 2", 3),
        ("Cryptography and Network Security", "William Stallings", "978-0134444284", "Information Security", "Pearson", "7th Edition", "3900.00", "Block A · Rack 3 · Row 1", 2),
        ("Electric Machinery Fundamentals", "Stephen J. Chapman", "978-0073529547", "Electrical Engineering", "McGraw-Hill", "5th Edition", "4200.00", "Block B · Rack 1 · Row 1", 3),
        ("Power System Analysis", "John J. Grainger", "978-0070612938", "Electrical Engineering", "McGraw-Hill", "2nd Edition", "3800.00", "Block B · Rack 1 · Row 2", 2),
        ("Shigley's Mechanical Engineering Design", "Richard G. Budynas", "978-0073398204", "Mechanical & Automotive", "McGraw-Hill", "11th Edition", "5100.00", "Block B · Rack 2 · Row 1", 3),
        ("Internal Combustion Engine Fundamentals", "John B. Heywood", "978-1260116106", "Mechanical & Automotive", "McGraw-Hill", "2nd Edition", "4600.00", "Block B · Rack 2 · Row 3", 2),
        ("Structural Analysis", "Russell C. Hibbeler", "978-0134610672", "Civil & Architecture", "Pearson", "10th Edition", "4100.00", "Block C · Rack 1 · Row 1", 3),
        ("Architecture: Form, Space, and Order", "Francis D. K. Ching", "978-1118745083", "Civil & Architecture", "Wiley", "4th Edition", "3700.00", "Block C · Rack 1 · Row 3", 2),
        ("Fashion Design: Process, Innovation and Practice", "Kathryn McKelvey", "978-0470655771", "Textile & Fashion", "Wiley", "2nd Edition", "2900.00", "Block C · Rack 2 · Row 2", 2),
        ("Apparel Manufacturing Technology", "T. Karthik", "978-1498763752", "Textile & Fashion", "CRC Press", "1st Edition", "3400.00", "Block C · Rack 2 · Row 3", 2),
        ("Database System Concepts", "Abraham Silberschatz", "978-0078022159", "Software Engineering", "McGraw-Hill", "7th Edition", "4300.00", "Block A · Rack 3 · Row 2", 3),
        ("Business Information Systems", "Paul Bocij", "978-1292220970", "Business & Management", "Pearson", "6th Edition", "3100.00", "Block D · Rack 1 · Row 1", 2),
        ("Advanced Engineering Mathematics", "Erwin Kreyszig", "978-0470458365", "Mathematics & Sciences", "Wiley", "10th Edition", "3950.00", "Block D · Rack 2 · Row 1", 4),
    ]

    books: list[Book] = []
    copies: list[BookCopy] = []
    acc_counter = 101
    for title, author, isbn, cat, pub, ed, price, shelf, num_copies in book_specs:
        bk = Book(
            title=title,
            author=author,
            isbn=isbn,
            category=cat,
            publisher=pub,
            edition=ed,
            price=Decimal(price),
            shelf_location=shelf,
            description=f"Recommended PTUT reference textbook for {cat}.",
        )
        session.add(bk)
        session.flush()
        books.append(bk)
        for idx in range(num_copies):
            cp = BookCopy(
                book_id=bk.id or 0,
                accession_no=f"ACC-2026-{acc_counter:05d}",
                status=CopyStatus.AVAILABLE,
                condition=BookCondition.GOOD,
                acquired_at=date(2025, 9, 1) + timedelta(days=(acc_counter % 90)),
            )
            acc_counter += 1
            session.add(cp)
            copies.append(cp)
    session.flush()

    # Helper to map first copy indices cleanly
    # Active issued (on time): Usman Ali has 2 active books
    loan_1 = Loan(
        copy_id=copies[0].id or 0,  # Clean Code #1
        student_id=students[0].id or 0,
        issued_by_user_id=None,
        issued_at=_dt_days_ago(5),
        due_date=_dt_days_ago(-9),
        status=LoanStatus.ISSUED,
    )
    copies[0].status = CopyStatus.ISSUED

    loan_2 = Loan(
        copy_id=copies[9].id or 0,  # Software Engineering #1
        student_id=students[0].id or 0,
        issued_by_user_id=None,
        issued_at=_dt_days_ago(3),
        due_date=_dt_days_ago(-11),
        status=LoanStatus.ISSUED,
    )
    copies[9].status = CopyStatus.ISSUED

    # Overdue loan: Ayesha Khan (18 days ago -> 4 days overdue)
    loan_3 = Loan(
        copy_id=copies[6].id or 0,  # AI Modern Approach #1
        student_id=students[1].id or 0,
        issued_by_user_id=None,
        issued_at=_dt_days_ago(18),
        due_date=_dt_days_ago(4),
        status=LoanStatus.OVERDUE,
    )
    copies[6].status = CopyStatus.ISSUED

    # Active issued: Hamza Raza
    loan_4 = Loan(
        copy_id=copies[19].id or 0,  # Shigley's #1
        student_id=students[4].id or 0,
        issued_by_user_id=None,
        issued_at=_dt_days_ago(8),
        due_date=_dt_days_ago(-6),
        status=LoanStatus.ISSUED,
    )
    copies[19].status = CopyStatus.ISSUED

    # Overdue loan: Hassan Sheikh (21 days ago -> 7 days overdue)
    loan_5 = Loan(
        copy_id=copies[14].id or 0,  # Electric Machinery #1
        student_id=students[13].id or 0,
        issued_by_user_id=None,
        issued_at=_dt_days_ago(21),
        due_date=_dt_days_ago(7),
        status=LoanStatus.OVERDUE,
    )
    copies[14].status = CopyStatus.ISSUED

    # Returned on time (good): Bilal Ahmed
    loan_6 = Loan(
        copy_id=copies[17].id or 0,  # Power System Analysis #1
        student_id=students[2].id or 0,
        issued_by_user_id=None,
        returned_to_user_id=None,
        issued_at=_dt_days_ago(28),
        due_date=_dt_days_ago(14),
        returned_at=_dt_days_ago(16),
        status=LoanStatus.RETURNED,
        return_condition=BookCondition.GOOD,
    )

    # Returned late + paid fine: Fatima Noor
    loan_7 = Loan(
        copy_id=copies[12].id or 0,  # Cryptography #1
        student_id=students[3].id or 0,
        issued_by_user_id=None,
        returned_to_user_id=None,
        issued_at=_dt_days_ago(30),
        due_date=_dt_days_ago(16),
        returned_at=_dt_days_ago(11),
        status=LoanStatus.RETURNED,
        return_condition=BookCondition.GOOD,
    )

    # Returned damaged: Saad Hussain
    loan_8 = Loan(
        copy_id=copies[22].id or 0,  # IC Engine #1
        student_id=students[6].id or 0,
        issued_by_user_id=None,
        returned_to_user_id=None,
        issued_at=_dt_days_ago(24),
        due_date=_dt_days_ago(10),
        returned_at=_dt_days_ago(10),
        status=LoanStatus.RETURNED,
        return_condition=BookCondition.DAMAGED,
        notes="Water stains on chapters 4–5.",
    )
    copies[22].status = CopyStatus.DAMAGED
    copies[22].condition = BookCondition.DAMAGED

    # Lost book loan: Zainab Malik
    loan_9 = Loan(
        copy_id=copies[24].id or 0,  # Structural Analysis #1
        student_id=students[5].id or 0,
        issued_by_user_id=None,
        issued_at=_dt_days_ago(40),
        due_date=_dt_days_ago(26),
        status=LoanStatus.LOST,
        notes="Reported lost during campus commute.",
    )
    copies[24].status = CopyStatus.LOST

    session.add_all([loan_1, loan_2, loan_3, loan_4, loan_5, loan_6, loan_7, loan_8, loan_9])
    session.add_all([copies[0], copies[6], copies[9], copies[14], copies[19], copies[22], copies[24]])
    session.flush()

    # 4. Loss record for Structural Analysis #1
    loss_1 = LossRecord(
        copy_id=copies[24].id or 0,
        loan_id=loan_9.id,
        student_id=students[5].id or 0,
        reported_by_user_id=None,
        reported_at=_dt_days_ago(12),
        reason="Misplaced during site survey commute between Township and Main Campus.",
        status=LossStatus.LOST,
    )
    session.add(loss_1)
    session.flush()

    # 5. Fines (paid, unpaid, waived)
    fine_1 = Fine(
        receipt_no="RCPT-2026-0001",
        student_id=students[3].id or 0,
        loan_id=loan_7.id,
        fine_type=FineType.LATE,
        amount=Decimal("50.00"),
        calculation_detail="5 late day(s) x Rs. 10.00/day",
        status=FineStatus.PAID,
        issued_at=_dt_days_ago(11),
        paid_at=_dt_days_ago(10),
        handled_by_user_id=None,
    )
    fine_2 = Fine(
        receipt_no="RCPT-2026-0002",
        student_id=students[6].id or 0,
        loan_id=loan_8.id,
        fine_type=FineType.DAMAGE,
        amount=Decimal("1150.00"),
        calculation_detail="Damaged (25% of Rs. 4600.00)",
        status=FineStatus.UNPAID,
        issued_at=_dt_days_ago(10),
    )
    fine_3 = Fine(
        receipt_no="RCPT-2026-0003",
        student_id=students[5].id or 0,
        loan_id=loan_9.id,
        loss_record_id=loss_1.id,
        fine_type=FineType.LOST,
        amount=Decimal("4600.00"),
        calculation_detail="Book price Rs. 4100.00 + processing Rs. 500.00",
        status=FineStatus.UNPAID,
        issued_at=_dt_days_ago(12),
    )
    fine_4 = Fine(
        receipt_no="RCPT-2026-0004",
        student_id=students[1].id or 0,
        loan_id=loan_3.id,
        fine_type=FineType.LATE,
        amount=Decimal("40.00"),
        calculation_detail="4 late day(s) x Rs. 10.00/day (interim overdue notice)",
        status=FineStatus.UNPAID,
        issued_at=_dt_days_ago(1),
    )
    fine_5 = Fine(
        receipt_no="RCPT-2026-0005",
        student_id=students[2].id or 0,
        fine_type=FineType.LATE,
        amount=Decimal("20.00"),
        calculation_detail="2 late day(s) x Rs. 10.00/day",
        status=FineStatus.WAIVED,
        issued_at=_dt_days_ago(20),
        waived_at=_dt_days_ago(19),
        waive_reason="Approved medical leave certificate submitted to library office.",
        handled_by_user_id=None,
    )
    session.add_all([fine_1, fine_2, fine_3, fine_4, fine_5])

    # 6. Seeded Activity Logs
    logs = [
        ActivityLog(
            action=ActivityAction.BOOK_ISSUED,
            actor_user_id=None,
            student_id=students[0].id,
            book_id=books[0].id,
            copy_id=copies[0].id,
            department=students[0].department,
            section=students[0].section,
            summary="Issued 'Clean Code' (ACC-2026-00101) to Usman Ali (PTUT-SET-23-001, Sec A).",
            created_at=_dt_days_ago(5),
        ),
        ActivityLog(
            action=ActivityAction.BOOK_ISSUED,
            actor_user_id=None,
            student_id=students[0].id,
            book_id=books[3].id,
            copy_id=copies[9].id,
            department=students[0].department,
            section=students[0].section,
            summary="Issued 'Software Engineering' (ACC-2026-00110) to Usman Ali (PTUT-SET-23-001, Sec A).",
            created_at=_dt_days_ago(3),
        ),
        ActivityLog(
            action=ActivityAction.BOOK_DAMAGED,
            actor_user_id=None,
            student_id=students[6].id,
            book_id=books[8].id,
            copy_id=copies[22].id,
            department=students[6].department,
            section=students[6].section,
            summary="Returned 'Internal Combustion Engine Fundamentals' (ACC-2026-00123) in damaged condition. Fine RCPT-2026-0002 applied.",
            created_at=_dt_days_ago(10),
        ),
        ActivityLog(
            action=ActivityAction.FINE_PAID,
            actor_user_id=None,
            student_id=students[3].id,
            department=students[3].department,
            section=students[3].section,
            summary="Collected Rs. 50.00 for late return receipt RCPT-2026-0001 from Fatima Noor.",
            created_at=_dt_days_ago(10, hour=14),
        ),
        ActivityLog(
            action=ActivityAction.BOOK_LOST,
            actor_user_id=None,
            student_id=students[5].id,
            book_id=books[9].id,
            copy_id=copies[24].id,
            department=students[5].department,
            section=students[5].section,
            summary="Marked 'Structural Analysis' (ACC-2026-00125) as LOST (Zainab Malik, PTUT-CET-23-011). Fine RCPT-2026-0003 created.",
            created_at=_dt_days_ago(12),
        ),
        ActivityLog(
            action=ActivityAction.FINE_WAIVED,
            actor_user_id=None,
            student_id=students[2].id,
            department=students[2].department,
            section=students[2].section,
            summary="Waived Rs. 20.00 on receipt RCPT-2026-0005 for Bilal Ahmed (approved medical leave).",
            created_at=_dt_days_ago(19),
        ),
    ]
    session.add_all(logs)


def seed_database() -> None:
    """Populate realistic PTUT sample books, students, and records once (no default logins)."""
    if os.getenv("SEED_SAMPLE_DATA", "true").lower() not in ("1", "true", "yes"):
        return

    with get_session() as session:
        existing_books = session.exec(select(func.count(Book.id))).one() or 0
        if existing_books > 0:
            return
        ensure_default_settings(session)
        _add_sample_records(session)
        session.commit()

    import_pdf_roster_students()


def reset_sample_data(session: Session) -> None:
    """Replace every library record with the sample dataset, keeping admin logins.

    Everything happens in one transaction, so a failure leaves the old data intact.
    """
    settings = ensure_default_settings(session)
    defaults = LibrarySettings()
    for field in RESETTABLE_SETTINGS:
        setattr(settings, field, getattr(defaults, field))
    session.add(settings)

    # Children first, so foreign keys always stay valid.
    for model in (ActivityLog, Fine, LossRecord, Loan, BookCopy, Book, Student):
        session.exec(delete(model))
    session.expunge_all()

    _add_sample_records(session)
    session.flush()
    _add_roster_students(session)
    session.commit()


def _add_roster_students(session: Session) -> int:
    """Idempotently add the 201 students extracted from the attached PDF roster.

    Existing records and transaction history are preserved untouched. Missing fields
    (semester, email, phone) are left None/empty — never invented.
    """
    imported = 0
    existing_rolls = {
        row.strip().upper()
        for row in session.exec(select(Student.roll_number)).all()
        if row
    }
    for roll_no, full_name, department, section in PDF_STUDENT_ROSTER:
        norm_roll = roll_no.strip().upper()
        if norm_roll in existing_rolls:
            continue
        session.add(
            Student(
                user_id=None,
                roll_number=norm_roll,
                full_name=full_name.strip(),
                faculty=DEPT_TO_FACULTY.get(
                    department, "Faculty of Business and Information Technology"
                ),
                department=department,
                semester=None,
                section=section.strip().upper(),
                email="",
                phone="",
            )
        )
        existing_rolls.add(norm_roll)
        imported += 1
    return imported


def import_pdf_roster_students() -> int:
    """Add any missing roster students and return how many were added."""
    with get_session() as session:
        imported = _add_roster_students(session)
        if imported > 0:
            session.commit()
    return imported
