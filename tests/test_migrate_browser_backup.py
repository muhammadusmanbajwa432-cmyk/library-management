from __future__ import annotations

import hashlib
import unittest

from sqlalchemy import create_engine, func, inspect
from sqlmodel import Session, SQLModel, select

from ptut_library.database import _ensure_fine_source_columns
from ptut_library.migrate_browser_backup import import_browser_backup
from ptut_library.models import ActivityLog, Book, BookCopy, Fine, Loan, LossRecord, User
from ptut_library.services.auth_service import verify_password


def _backup() -> dict:
    return {
        "format": "ptut-library-browser-backup",
        "version": 1,
        "data": {
            "users": [
                {
                    "id": "user-1",
                    "username": "operator",
                    "fullName": "Library Operator",
                    "role": "admin",
                    "isActive": True,
                }
            ],
            "students": [
                {
                    "id": "student-1",
                    "rollNumber": "PTUT-SET-23-001",
                    "fullName": "Test Student",
                    "faculty": "Faculty of Business and Information Technology",
                    "department": "Software Engineering Technology",
                    "semester": 5,
                    "section": "A",
                    "email": "",
                    "phone": "",
                    "isArchived": False,
                    "createdAt": "2026-01-01T10:00:00.000Z",
                    "updatedAt": "2026-01-01T10:00:00.000Z",
                }
            ],
            "books": [
                {
                    "id": "book-1",
                    "title": "Test Book",
                    "author": "Test Author",
                    "isbn": "9780000000001",
                    "category": "Software Engineering",
                    "publisher": "Test Press",
                    "edition": "1st Edition",
                    "price": 1250,
                    "shelfLocation": "Block A",
                    "description": "",
                    "isArchived": False,
                    "createdAt": "2026-01-01T10:00:00.000Z",
                }
            ],
            "copies": [
                {
                    "id": "copy-1",
                    "bookId": "book-1",
                    "accessionNo": "ACC-2026-00101",
                    "status": "available",
                    "condition": "good",
                    "shelfOverride": "",
                    "acquiredAt": "2026-01-01",
                    "notes": "",
                }
            ],
            "loans": [
                {
                    "id": "loan-1",
                    "copyId": "copy-1",
                    "studentId": "student-1",
                    "issuedByUserId": "user-1",
                    "issuedByName": "Library Operator",
                    "returnedToUserId": "user-1",
                    "returnedToName": "Library Operator",
                    "issuedAt": "2026-01-01T10:00:00.000Z",
                    "dueDate": "2026-01-15T10:00:00.000Z",
                    "returnedAt": "2026-01-10T10:00:00.000Z",
                    "status": "returned",
                    "returnCondition": "good",
                    "notes": "",
                }
            ],
            "lossRecords": [
                {
                    "id": "loss-1",
                    "copyId": "copy-1",
                    "loanId": "loan-1",
                    "studentId": "student-1",
                    "reportedByName": "Library Operator",
                    "reportedAt": "2026-01-01T10:00:00.000Z",
                    "reason": "Imported test loss",
                    "status": "recovered",
                    "recoveredAt": "2026-01-02T10:00:00.000Z",
                    "recoveredByName": "Library Operator",
                    "recoveredCondition": "good",
                    "recoveryNotes": "",
                }
            ],
            "fines": [
                {
                    "id": "fine-1",
                    "receiptNo": "RCPT-2026-0001",
                    "studentId": "student-1",
                    "loanId": "loan-1",
                    "lossRecordId": "loss-1",
                    "bookId": "book-1",
                    "copyId": "copy-1",
                    "fineType": "damage",
                    "amount": 12.5,
                    "calculationDetail": "Imported test fine",
                    "status": "unpaid",
                    "issuedAt": "2026-01-01T10:00:00.000Z",
                    "paidAt": None,
                    "waivedAt": None,
                    "waiveReason": None,
                    "handledByName": None,
                }
            ],
            "activityLogs": [
                {
                    "id": "activity-1",
                    "action": "book_added",
                    "actorName": "Library Operator",
                    "studentId": "student-1",
                    "bookId": "book-1",
                    "copyId": "copy-1",
                    "department": "Software Engineering Technology",
                    "section": "A",
                    "summary": "Imported test activity",
                    "createdAt": "2026-01-01T10:00:00.000Z",
                }
            ],
            "settings": {
                "loanPeriodDays": 14,
                "maxBooksPerStudent": 3,
                "lateFinePerDay": 10,
                "damageFinePctDamaged": 25,
                "damageFinePctTorn": 50,
                "lostProcessingCharge": 500,
                "blockOnOverdue": True,
                "blockOnUnpaidFines": True,
                "updatedAt": "2026-01-01T10:00:00.000Z",
                "updatedByName": "Test Admin",
            },
        },
    }


class BrowserBackupMigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
        )
        SQLModel.metadata.create_all(self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_import_preserves_links_and_scrypt_account_login(self) -> None:
        salt = bytes.fromhex("12" * 16)
        password_hash = hashlib.scrypt(
            b"correct horse",
            salt=salt,
            n=16384,
            r=8,
            p=1,
            dklen=64,
            maxmem=64 * 1024 * 1024,
        ).hex()
        counts = import_browser_backup(
            _backup(),
            self.engine,
            [
                {
                    "id": "adm-legacy",
                    "full_name": "Legacy Admin",
                    "username": "legacy.admin",
                    "password_salt": salt.hex(),
                    "password_hash": password_hash,
                }
            ],
        )

        self.assertEqual(counts["books"], 1)
        self.assertEqual(counts["fines"], 1)
        self.assertEqual(counts["loans"], 1)
        self.assertEqual(counts["lossRecords"], 1)
        self.assertEqual(counts["activityLogs"], 1)
        self.assertTrue(
            verify_password(
                "correct horse",
                f"scrypt${salt.hex()}${password_hash}",
            )
        )
        with Session(self.engine) as session:
            book = session.exec(select(Book)).one()
            copy = session.exec(select(BookCopy)).one()
            loan = session.exec(select(Loan)).one()
            loss = session.exec(select(LossRecord)).one()
            fine = session.exec(select(Fine)).one()
            activity = session.exec(select(ActivityLog)).one()
            admin = session.exec(select(User).where(User.username == "legacy.admin")).one()
            self.assertEqual(copy.book_id, book.id)
            self.assertEqual(loan.copy_id, copy.id)
            self.assertEqual(loss.loan_id, loan.id)
            self.assertEqual(fine.book_id, book.id)
            self.assertEqual(fine.copy_id, copy.id)
            self.assertEqual(fine.loan_id, loan.id)
            self.assertEqual(fine.loss_record_id, loss.id)
            self.assertEqual(activity.copy_id, copy.id)
            self.assertEqual(admin.password_hash, f"scrypt${salt.hex()}${password_hash}")

    def test_refuses_to_merge_and_leaves_existing_records_unchanged(self) -> None:
        import_browser_backup(_backup(), self.engine)

        with self.assertRaisesRegex(ValueError, "already contains library records"):
            import_browser_backup(_backup(), self.engine)

        with Session(self.engine) as session:
            self.assertEqual(
                session.exec(select(func.count()).select_from(Book)).one(),
                1,
            )

    def test_upgrades_existing_fine_table_for_imported_book_copy_links(self) -> None:
        with self.engine.begin() as connection:
            connection.exec_driver_sql("DROP TABLE fines")
            connection.exec_driver_sql("CREATE TABLE fines (id INTEGER PRIMARY KEY)")

        _ensure_fine_source_columns(self.engine)
        columns = {column["name"] for column in inspect(self.engine).get_columns("fines")}

        self.assertIn("book_id", columns)
        self.assertIn("copy_id", columns)


if __name__ == "__main__":
    unittest.main()
