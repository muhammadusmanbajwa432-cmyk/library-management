import React, { useState } from 'react';
import {
  BookCheck,
  BookOpen,
  BookPlus,
  FileSpreadsheet,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Receipt,
  SearchX,
  Settings,
  Sun,
  Users,
  X,
} from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import type { AppView } from '../types/library';

interface NavItem {
  id: AppView;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const ADMIN_NAV: NavItem[] = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'books', label: 'Books & Copies', icon: BookOpen },
  { id: 'students', label: 'Students', icon: Users },
  { id: 'issue', label: 'Issue Book', icon: BookPlus },
  { id: 'returns', label: 'Returns', icon: BookCheck },
  { id: 'lost', label: 'Lost & Recovery', icon: SearchX },
  { id: 'fines', label: 'Fines & Receipts', icon: Receipt },
  { id: 'activity', label: 'Activity Log', icon: History },
  { id: 'reports', label: 'Reports', icon: FileSpreadsheet },
  { id: 'settings', label: 'Settings', icon: Settings },
];

const STUDENT_NAV: NavItem[] = [
  { id: 'my-library', label: 'My Overview', icon: LayoutDashboard },
  { id: 'books', label: 'Search Catalogue', icon: BookOpen },
  { id: 'fines', label: 'My Fines', icon: Receipt },
];

const VIEW_TITLES: Record<AppView, string> = {
  dashboard: 'Dashboard',
  'my-library': 'My Overview',
  books: 'Books & Copies',
  students: 'Students',
  'student-profile': 'Student Profile',
  issue: 'Issue Book',
  returns: 'Returns',
  lost: 'Lost & Recovery',
  fines: 'Fines & Receipts',
  activity: 'Activity Log',
  reports: 'Reports',
  settings: 'Settings',
};

export function Layout({
  activeView,
  onNavigate,
  children,
}: {
  activeView: AppView;
  onNavigate: (view: AppView) => void;
  children: React.ReactNode;
}) {
  const { currentUser, isAdmin, darkMode, toggleDarkMode, logout, toast, clearToast } =
    useLibrary();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const navItems = isAdmin ? ADMIN_NAV : STUDENT_NAV;

  const sidebarInner = (
    <div className="flex flex-col h-full">
      <div className="px-5 py-5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-3">
        <img
          src="/assets/aistudio/image_9176bcb2.png"
          alt="PTUT Logo"
          className="w-9 h-9 object-contain shrink-0 rounded-full bg-white p-0.5"
        />
        <div className="min-w-0">
          <div className="text-base font-semibold tracking-tight text-blue-900 dark:text-blue-400 leading-tight">
            PTUT Library
          </div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 truncate">
            Punjab Tianjin University
          </div>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active =
            activeView === item.id || (activeView === 'student-profile' && item.id === 'students');
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                onNavigate(item.id);
                setDrawerOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors cursor-pointer whitespace-nowrap ${
                active
                  ? 'bg-blue-900 text-white dark:bg-blue-600 dark:text-white'
                  : 'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-200 dark:border-slate-800 space-y-3">
        <div>
          <p className="text-sm font-semibold text-slate-900 dark:text-slate-100 truncate">
            {currentUser?.fullName}
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400 truncate font-mono">
            {currentUser?.username ? `@${currentUser.username} · Admin` : 'Admin'}
          </p>
        </div>
        <button
          type="button"
          onClick={logout}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 px-3 py-2 text-sm font-medium text-slate-700 dark:text-slate-200 transition-colors cursor-pointer"
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-64 lg:flex-col border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 z-20 no-print">
        {sidebarInner}
      </aside>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex no-print">
          <div className="fixed inset-0 bg-slate-950/50" onClick={() => setDrawerOpen(false)} />
          <div className="relative w-64 max-w-[82vw] h-full bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 z-50">
            <button
              type="button"
              onClick={() => setDrawerOpen(false)}
              className="absolute top-4 right-3 p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
              aria-label="Close navigation"
            >
              <X className="w-4 h-4" />
            </button>
            {sidebarInner}
          </div>
        </div>
      )}

      {/* Main Column */}
      <div className="lg:pl-64 flex flex-col min-h-screen">
        <header className="sticky top-0 z-10 h-14 flex items-center justify-between gap-4 px-4 sm:px-6 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 no-print">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setDrawerOpen(true)}
              className="lg:hidden p-2 -ml-2 rounded-lg text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-sm font-semibold text-slate-900 dark:text-slate-100 whitespace-nowrap truncate">
              {VIEW_TITLES[activeView]}
            </span>
          </div>

          <button
            type="button"
            onClick={toggleDarkMode}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer whitespace-nowrap shrink-0"
            aria-label="Toggle dark mode"
          >
            {darkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            <span>{darkMode ? 'Light' : 'Dark'}</span>
          </button>
        </header>

        <main className="flex-1 w-full max-w-[1360px] mx-auto p-4 sm:p-6 lg:p-8">
          {toast && (
            <div
              className={`mb-5 flex items-center justify-between gap-3 rounded-lg border px-4 py-3 text-sm no-print ${
                toast.tone === 'error'
                  ? 'border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/60 text-red-800 dark:text-red-300'
                  : 'border-emerald-200 dark:border-emerald-900 bg-emerald-50 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300'
              }`}
            >
              <span>{toast.text}</span>
              <button
                type="button"
                onClick={clearToast}
                className="p-1 rounded hover:bg-black/5 dark:hover:bg-white/10 cursor-pointer"
                aria-label="Dismiss notification"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
