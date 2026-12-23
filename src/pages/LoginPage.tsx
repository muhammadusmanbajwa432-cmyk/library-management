import React, { useState } from 'react';
import { AlertCircle, CheckCircle2, Moon, Sun } from 'lucide-react';
import { useLibrary } from '../context/LibraryContext';
import { UNIVERSITY_NAME } from '../data/constants';
import { Field, btnPrimaryCls, inputCls } from '../components/ui';

type AuthTab = 'login' | 'signup';

export function LoginPage() {
  const { login, signup, darkMode, toggleDarkMode } = useLibrary();
  const [tab, setTab] = useState<AuthTab>('login');

  // Login fields (username + password only)
  const [loginUsername, setLoginUsername] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginError, setLoginError] = useState('');
  const [loginSuccess, setLoginSuccess] = useState('');
  const [loginSubmitting, setLoginSubmitting] = useState(false);

  // Sign Up fields
  const [fullName, setFullName] = useState('');
  const [signupUsername, setSignupUsername] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [signupError, setSignupError] = useState('');
  const [signupSubmitting, setSignupSubmitting] = useState(false);

  const switchTab = (next: AuthTab) => {
    setTab(next);
    setLoginError('');
    setSignupError('');
    if (next === 'signup') {
      setLoginSuccess('');
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError('');
    setLoginSuccess('');
    setLoginSubmitting(true);
    const res = await login(loginUsername, loginPassword);
    setLoginSubmitting(false);
    if (!res.ok) {
      setLoginError(res.message);
    }
  };

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    setSignupError('');
    setLoginError('');
    setLoginSuccess('');

    if (fullName.trim().length < 2) {
      setSignupError('Full name must be at least 2 characters.');
      return;
    }
    if (!/^[a-zA-Z0-9._-]{3,40}$/.test(signupUsername.trim())) {
      setSignupError(
        'Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens.',
      );
      return;
    }
    if (signupPassword.length < 8) {
      setSignupError('Password must be at least 8 characters long.');
      return;
    }
    if (signupPassword !== confirmPassword) {
      setSignupError('Passwords do not match.');
      return;
    }

    setSignupSubmitting(true);
    const res = await signup({
      fullName: fullName.trim(),
      username: signupUsername.trim(),
      password: signupPassword,
      confirmPassword,
    });
    setSignupSubmitting(false);

    if (!res.ok) {
      setSignupError(res.message);
      return;
    }

    // Switch to Login tab; open dashboard only after explicit login.
    const createdUsername = res.username || signupUsername.trim().toLowerCase();
    setLoginUsername(createdUsername);
    setLoginPassword('');
    setFullName('');
    setSignupUsername('');
    setSignupPassword('');
    setConfirmPassword('');
    setTab('login');
    setLoginSuccess(
      `Admin account '${createdUsername}' created. Please log in to open the dashboard.`,
    );
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 font-sans p-4 sm:p-6">
      <div className="relative w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 sm:p-8 shadow-sm">
        <button
          type="button"
          onClick={toggleDarkMode}
          className="absolute top-4 right-4 p-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"
          aria-label="Toggle dark mode"
        >
          {darkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </button>

        {/* PTUT Logo & Heading */}
        <div className="flex flex-col items-center text-center space-y-2 mb-6">
          <img
            src="/assets/aistudio/image_9176bcb2.png"
            alt={`${UNIVERSITY_NAME} Logo`}
            className="w-24 h-24 object-contain rounded-full bg-white p-1"
          />
          <h1 className="text-xl sm:text-[22px] font-semibold tracking-tight text-slate-900 dark:text-slate-100 leading-snug pt-1">
            Punjab Tianjin University of Technology
          </h1>
          <p className="text-sm font-medium text-blue-900 dark:text-blue-400">
            Library Management System
          </p>
        </div>

        {/* Two Tabs: Sign Up / Login */}
        <div
          role="tablist"
          aria-label="Admin authentication"
          className="grid grid-cols-2 gap-1 p-1 rounded-lg bg-slate-100 dark:bg-slate-800 mb-5"
        >
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'signup'}
            onClick={() => switchTab('signup')}
            className={`h-9 rounded-md text-sm font-semibold transition-all cursor-pointer ${
              tab === 'signup'
                ? 'bg-white dark:bg-slate-900 text-blue-900 dark:text-blue-400 shadow-xs'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            Sign Up
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'login'}
            onClick={() => switchTab('login')}
            className={`h-9 rounded-md text-sm font-semibold transition-all cursor-pointer ${
              tab === 'login'
                ? 'bg-white dark:bg-slate-900 text-blue-900 dark:text-blue-400 shadow-xs'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            Login
          </button>
        </div>

        {tab === 'signup' ? (
          <form onSubmit={handleSignup} className="space-y-3.5" noValidate>
            {signupError && (
              <div className="flex items-start gap-2 rounded-lg border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/60 px-3 py-2.5 text-sm text-red-700 dark:text-red-300">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{signupError}</span>
              </div>
            )}

            <Field label="Full Name">
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Enter your full name"
                className={inputCls}
                autoComplete="name"
                required
              />
            </Field>

            <Field label="Username">
              <input
                type="text"
                value={signupUsername}
                onChange={(e) => setSignupUsername(e.target.value)}
                placeholder="3–40 characters (letters, numbers, . _ -)"
                className={inputCls}
                autoComplete="username"
                required
              />
            </Field>

            <Field label="Password">
              <input
                type="password"
                value={signupPassword}
                onChange={(e) => setSignupPassword(e.target.value)}
                placeholder="At least 8 characters"
                className={inputCls}
                autoComplete="new-password"
                required
              />
            </Field>

            <Field label="Confirm Password">
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your password"
                className={inputCls}
                autoComplete="new-password"
                required
              />
            </Field>

            <button
              type="submit"
              disabled={signupSubmitting}
              className={`${btnPrimaryCls} w-full h-11 mt-1`}
            >
              {signupSubmitting ? 'Creating account...' : 'Sign Up'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleLogin} className="space-y-4" noValidate>
            {loginError && (
              <div className="flex items-start gap-2 rounded-lg border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/60 px-3 py-2.5 text-sm text-red-700 dark:text-red-300">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{loginError}</span>
              </div>
            )}

            {loginSuccess && (
              <div className="flex items-start gap-2 rounded-lg border border-emerald-200 dark:border-emerald-900 bg-emerald-50 dark:bg-emerald-950/60 px-3 py-2.5 text-sm text-emerald-800 dark:text-emerald-300">
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{loginSuccess}</span>
              </div>
            )}

            <Field label="Username">
              <input
                type="text"
                value={loginUsername}
                onChange={(e) => setLoginUsername(e.target.value)}
                placeholder="Enter your admin username"
                className={inputCls}
                autoComplete="username"
                required
              />
            </Field>

            <Field label="Password">
              <input
                type="password"
                value={loginPassword}
                onChange={(e) => setLoginPassword(e.target.value)}
                placeholder="Enter your password"
                className={inputCls}
                autoComplete="current-password"
                required
              />
            </Field>

            <button
              type="submit"
              disabled={loginSubmitting}
              className={`${btnPrimaryCls} w-full h-11 mt-1`}
            >
              {loginSubmitting ? 'Logging in...' : 'Login'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
