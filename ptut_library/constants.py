"""Shared PTUT academic constants (faculties, departments, categories, sections)."""

from __future__ import annotations

FACULTIES: list[str] = [
    "Faculty of Business and Information Technology",
    "Faculty of Electric, Auto & Mechanical Engineering Technology",
    "Faculty of Civil & Architectural Engineering Technology",
    "Faculty of Fashion Design and Textile Engineering Technology",
    "Department of Humanities and Basic Sciences",
]

DEPARTMENTS: list[str] = [
    "Software Engineering Technology",
    "Artificial Intelligence Engineering Technology",
    "Information Security Engineering Technology",
    "BBIT",
    "Electrical Engineering Technology",
    "Mechanical Engineering Technology",
    "Automotive Engineering Technology",
    "Civil Engineering Technology",
    "Architecture Technology",
    "Fashion Design Technology",
    "Garment Engineering Technology",
    "Printing, Packaging & Graphics Engineering Technology",
]

DEPT_TO_FACULTY: dict[str, str] = {
    "Software Engineering Technology": "Faculty of Business and Information Technology",
    "Artificial Intelligence Engineering Technology": "Faculty of Business and Information Technology",
    "Information Security Engineering Technology": "Faculty of Business and Information Technology",
    "BBIT": "Faculty of Business and Information Technology",
    "Electrical Engineering Technology": "Faculty of Electric, Auto & Mechanical Engineering Technology",
    "Mechanical Engineering Technology": "Faculty of Electric, Auto & Mechanical Engineering Technology",
    "Automotive Engineering Technology": "Faculty of Electric, Auto & Mechanical Engineering Technology",
    "Civil Engineering Technology": "Faculty of Civil & Architectural Engineering Technology",
    "Architecture Technology": "Faculty of Civil & Architectural Engineering Technology",
    "Fashion Design Technology": "Faculty of Fashion Design and Textile Engineering Technology",
    "Garment Engineering Technology": "Faculty of Fashion Design and Textile Engineering Technology",
    "Printing, Packaging & Graphics Engineering Technology": "Faculty of Fashion Design and Textile Engineering Technology",
}

BOOK_CATEGORIES: list[str] = [
    "Computer Science & AI",
    "Software Engineering",
    "Information Security",
    "Electrical Engineering",
    "Mechanical & Automotive",
    "Civil & Architecture",
    "Textile & Fashion",
    "Business & Management",
    "Mathematics & Sciences",
]

SECTIONS: list[str] = ["A", "B", "C"]
SEMESTERS: list[str] = ["1", "2", "3", "4", "5", "6", "7", "8"]
