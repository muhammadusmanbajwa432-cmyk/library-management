import React, { useEffect, useState } from 'react';
import { Layout } from './components/Layout';
import { LibraryProvider, useLibrary } from './context/LibraryContext';
import { ActivityPage, ReportsPage, SettingsPage } from './pages/AdminPages';
import { BooksPage } from './pages/BooksPage';
import { IssuePage, LostPage, ReturnsPage } from './pages/CirculationPages';
import { AdminDashboardPage } from './pages/DashboardPage';
import { FinesPage } from './pages/FinesPage';
import { LoginPage } from './pages/LoginPage';
import { StudentProfilePage, StudentsPage } from './pages/StudentsPage';
import type { AppView } from './types/library';

function AppShell() {
  const { ready, currentUser, isAdmin } = useLibrary();
  const [view, setView] = useState<AppView>('dashboard');
  const [selectedStudentId, setSelectedStudentId] = useState<string>('');

  useEffect(() => {
    if (!currentUser) return;
    if (view === 'my-library') setView('dashboard');
  }, [currentUser, view]);

  if (!ready) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 text-sm text-slate-500">
        Loading PTUT Library...
      </div>
    );
  }

  if (!currentUser) {
    return <LoginPage />;
  }

  const handleNavigate = (next: AppView) => {
    if (!isAdmin) return;
    setView(next);
  };

  let body: React.ReactNode = null;
  if (view === 'dashboard' && isAdmin) {
    body = <AdminDashboardPage onNavigate={handleNavigate} />;
  } else if (view === 'my-library') {
    body = <AdminDashboardPage onNavigate={handleNavigate} />;
  } else if (view === 'books') {
    body = <BooksPage />;
  } else if (view === 'students' && isAdmin) {
    body = (
      <StudentsPage
        onViewProfile={(id) => {
          setSelectedStudentId(id);
          setView('student-profile');
        }}
      />
    );
  } else if (view === 'student-profile' && isAdmin) {
    body = (
      <StudentProfilePage
        studentId={selectedStudentId}
        onBack={() => setView('students')}
      />
    );
  } else if (view === 'issue' && isAdmin) {
    body = <IssuePage />;
  } else if (view === 'returns' && isAdmin) {
    body = <ReturnsPage />;
  } else if (view === 'lost' && isAdmin) {
    body = <LostPage />;
  } else if (view === 'fines') {
    body = <FinesPage />;
  } else if (view === 'activity' && isAdmin) {
    body = <ActivityPage />;
  } else if (view === 'reports' && isAdmin) {
    body = <ReportsPage />;
  } else if (view === 'settings' && isAdmin) {
    body = <SettingsPage />;
  } else {
    body = <AdminDashboardPage onNavigate={handleNavigate} />;
  }

  return (
    <Layout activeView={view} onNavigate={handleNavigate}>
      {body}
    </Layout>
  );
}

export default function App() {
  return (
    <LibraryProvider>
      <AppShell />
    </LibraryProvider>
  );
}
