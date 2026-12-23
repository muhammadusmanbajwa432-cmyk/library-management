export const UNIVERSITY_NAME = 'Punjab Tianjin University of Technology (PTUT)';
export const UNIVERSITY_CITY = 'Lahore, Pakistan';

export const DEPARTMENTS: string[] = [
  'Software Engineering Technology',
  'Artificial Intelligence Engineering Technology',
  'Information Security Engineering Technology',
  'BBIT',
  'Electrical Engineering Technology',
  'Mechanical Engineering Technology',
  'Automotive Engineering Technology',
  'Civil Engineering Technology',
  'Architecture Technology',
  'Fashion Design Technology',
  'Garment Engineering Technology',
  'Printing, Packaging & Graphics Engineering Technology',
];

export const DEPT_TO_FACULTY: Record<string, string> = {
  'Software Engineering Technology': 'Faculty of Business and Information Technology',
  'Artificial Intelligence Engineering Technology': 'Faculty of Business and Information Technology',
  'Information Security Engineering Technology': 'Faculty of Business and Information Technology',
  BBIT: 'Faculty of Business and Information Technology',
  'Electrical Engineering Technology': 'Faculty of Electric, Auto & Mechanical Engineering Technology',
  'Mechanical Engineering Technology': 'Faculty of Electric, Auto & Mechanical Engineering Technology',
  'Automotive Engineering Technology': 'Faculty of Electric, Auto & Mechanical Engineering Technology',
  'Civil Engineering Technology': 'Faculty of Civil & Architectural Engineering Technology',
  'Architecture Technology': 'Faculty of Civil & Architectural Engineering Technology',
  'Fashion Design Technology': 'Faculty of Fashion Design and Textile Engineering Technology',
  'Garment Engineering Technology': 'Faculty of Fashion Design and Textile Engineering Technology',
  'Printing, Packaging & Graphics Engineering Technology':
    'Faculty of Fashion Design and Textile Engineering Technology',
};

export const BOOK_CATEGORIES: string[] = [
  'Computer Science & AI',
  'Software Engineering',
  'Information Security',
  'Electrical Engineering',
  'Mechanical & Automotive',
  'Civil & Architecture',
  'Textile & Fashion',
  'Business & Management',
  'Mathematics & Sciences',
];

export const SECTIONS: string[] = ['A', 'B', 'C'];
export const SEMESTERS: number[] = [1, 2, 3, 4, 5, 6, 7, 8];

export function formatRs(amount: number): string {
  return `Rs. ${amount.toLocaleString('en-PK', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatDate(iso?: string): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function formatDateTime(iso?: string): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return `${d.toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })} · ${d.toLocaleTimeString('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })}`;
}

export function daysLateFrom(dueIso: string, returnDate: Date = new Date()): number {
  const due = new Date(dueIso);
  const dueMid = new Date(due.getFullYear(), due.getMonth(), due.getDate()).getTime();
  const retMid = new Date(
    returnDate.getFullYear(),
    returnDate.getMonth(),
    returnDate.getDate(),
  ).getTime();
  const diff = Math.floor((retMid - dueMid) / (1000 * 60 * 60 * 24));
  return Math.max(0, diff);
}

export function formatActionLabel(action: string): string {
  return action
    .split('_')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}
