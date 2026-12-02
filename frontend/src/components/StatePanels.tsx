import React from "react";

export function SentimentBadge({ value }: { value: string | null | undefined }) {
  if (!value) {
    return (
      <span className="inline-block px-2 py-0.5 text-xs font-medium rounded border border-slate-200 bg-slate-100 text-slate-700">
        Belum dilabeli
      </span>
    );
  }

  const normalized = value.toLowerCase();
  if (normalized === "positif") {
    return (
      <span className="inline-block px-2 py-0.5 text-xs font-semibold rounded border border-emerald-200 bg-emerald-50 text-emerald-900">
        Positif
      </span>
    );
  }
  if (normalized === "netral") {
    return (
      <span className="inline-block px-2 py-0.5 text-xs font-semibold rounded border border-amber-200 bg-amber-50 text-amber-900">
        Netral
      </span>
    );
  }
  if (normalized === "negatif") {
    return (
      <span className="inline-block px-2 py-0.5 text-xs font-semibold rounded border border-red-200 bg-red-50 text-red-900">
        Negatif
      </span>
    );
  }

  return (
    <span className="inline-block px-2 py-0.5 text-xs font-medium rounded border border-slate-200 bg-slate-100 text-slate-800">
      {value}
    </span>
  );
}

export function LoadingPanel({ message = "Memuat data dari server..." }: { message?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="bg-white border border-[#dce1e8] rounded-lg p-10 text-center"
    >
      <div className="inline-block w-6 h-6 border-2 border-[#dce1e8] border-t-[#1d4ed8] rounded-full animate-spin mb-3" />
      <p className="text-sm font-medium text-[#475569]">{message}</p>
    </div>
  );
}

export function ErrorPanel({
  title = "Gagal memuat data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="bg-red-50 border border-red-200 rounded-lg p-6 text-left"
    >
      <h2 className="text-base font-bold text-red-900 mb-1">{title}</h2>
      <p className="text-sm text-red-800 mb-4">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center justify-center min-h-[40px] px-4 py-2 text-sm font-semibold rounded-md bg-red-800 text-white hover:bg-red-900 active:bg-red-950 transition-colors"
        >
          Coba Muat Ulang
        </button>
      )}
    </div>
  );
}

export function EmptyPanel({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="bg-white border border-[#dce1e8] rounded-lg p-10 text-center">
      <h2 className="text-base font-bold text-[#0f172a] mb-1.5">{title}</h2>
      <p className="text-sm text-[#475569] max-w-md mx-auto mb-5">{description}</p>
      {action}
    </div>
  );
}
