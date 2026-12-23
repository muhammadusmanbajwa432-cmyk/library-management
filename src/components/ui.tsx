import React from 'react';
import { Inbox, X } from 'lucide-react';

export const inputCls =
  'w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm text-slate-900 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-800/30 dark:focus:ring-blue-400/40 focus:border-blue-800 dark:focus:border-blue-400 transition-colors';

export const btnPrimaryCls =
  'inline-flex items-center justify-center gap-2 rounded-lg bg-blue-900 hover:bg-blue-800 dark:bg-blue-600 dark:hover:bg-blue-500 px-4 py-2 text-sm font-semibold text-white transition-colors whitespace-nowrap shrink-0 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed';

export const btnSecondaryCls =
  'inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 px-3.5 py-2 text-sm font-medium text-slate-800 dark:text-slate-100 transition-colors whitespace-nowrap shrink-0 cursor-pointer';

export const btnDangerCls =
  'inline-flex items-center justify-center gap-2 rounded-lg bg-red-600 hover:bg-red-700 dark:bg-red-700 dark:hover:bg-red-600 px-4 py-2 text-sm font-semibold text-white transition-colors whitespace-nowrap shrink-0 cursor-pointer';

export const cardCls =
  'rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900';

export const thCls =
  'px-4 py-3 text-left text-xs font-semibold text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 whitespace-nowrap';

export const tdCls =
  'px-4 py-3 text-sm text-slate-800 dark:text-slate-200 border-b border-slate-100 dark:border-slate-800/80 align-top';

export function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between mb-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {title}
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 max-w-2xl">{subtitle}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>}
    </div>
  );
}

export function KpiCard({
  label,
  value,
  subtext,
  tone = 'neutral',
}: {
  label: string;
  value: string | number;
  subtext?: string;
  tone?: 'neutral' | 'ok' | 'info' | 'warn' | 'danger';
}) {
  const toneCls: Record<string, string> = {
    neutral: 'text-slate-900 dark:text-slate-100',
    ok: 'text-emerald-700 dark:text-emerald-400',
    info: 'text-blue-700 dark:text-blue-400',
    warn: 'text-amber-700 dark:text-amber-400',
    danger: 'text-red-700 dark:text-red-400',
  };
  return (
    <div className={`${cardCls} p-5`}>
      <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
      <p className={`mt-1.5 font-mono tabular-nums text-2xl font-semibold ${toneCls[tone]}`}>
        {value}
      </p>
      {subtext && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 truncate">{subtext}</p>}
    </div>
  );
}

export function StatusText({ value }: { value: string }) {
  const lower = value.toLowerCase();
  const cls =
    lower === 'available' ||
    lower === 'paid' ||
    lower === 'returned' ||
    lower === 'recovered' ||
    lower === 'good'
      ? 'text-emerald-700 dark:text-emerald-400'
      : lower === 'issued'
        ? 'text-blue-700 dark:text-blue-400'
        : lower === 'damaged' || lower === 'torn'
          ? 'text-amber-700 dark:text-amber-400'
          : lower === 'overdue' || lower === 'lost' || lower === 'unpaid'
            ? 'text-red-700 dark:text-red-400'
            : 'text-slate-500 dark:text-slate-400';

  return (
    <span className={`text-xs font-semibold capitalize whitespace-nowrap ${cls}`}>
      {value}
    </span>
  );
}

export function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block space-y-1.5 w-full">
      <span className="text-xs font-semibold text-slate-600 dark:text-slate-400">{label}</span>
      {children}
    </label>
  );
}

export function EmptyState({ message, detail }: { message: string; detail?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
      <Inbox className="w-7 h-7 text-slate-400 dark:text-slate-600 mb-2" />
      <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">{message}</p>
      {detail && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 max-w-md">{detail}</p>}
    </div>
  );
}

export function Modal({
  open,
  title,
  onClose,
  children,
  maxWidth = 'max-w-2xl',
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  maxWidth?: string;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-[1px]"
      role="dialog"
      aria-modal="true"
    >
      <div
        className={`w-full ${maxWidth} max-h-[90vh] overflow-y-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-xl`}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 dark:border-slate-800 no-print">
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-500 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  danger = false,
  onCancel,
  onConfirm,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  danger?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  return (
    <Modal open={open} title={title} onClose={onCancel} maxWidth="max-w-md">
      <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{description}</p>
      <div className="mt-6 flex items-center justify-end gap-2">
        <button type="button" onClick={onCancel} className={btnSecondaryCls}>
          Cancel
        </button>
        <button
          type="button"
          onClick={onConfirm}
          className={danger ? btnDangerCls : btnPrimaryCls}
        >
          {confirmLabel}
        </button>
      </div>
    </Modal>
  );
}
