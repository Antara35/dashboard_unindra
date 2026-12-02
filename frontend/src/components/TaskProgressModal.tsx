"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, TaskStatus } from "@/lib/api";

interface TaskProgressModalProps {
  taskId: string | null;
  title: string;
  onClose: () => void;
  onCompleted?: (status: TaskStatus) => void;
}

export function TaskProgressModal({
  taskId,
  title,
  onClose,
  onCompleted,
}: TaskProgressModalProps) {
  const [status, setStatus] = useState<TaskStatus>({
    status: "pending",
    percent: 0,
    message: "Menghubungi worker Python...",
  });

  useEffect(() => {
    if (!taskId) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const poll = async () => {
      try {
        const res = await apiFetch<TaskStatus>(`/api/task-status/${taskId}`);
        if (!active) return;
        setStatus(res);

        if (res.status === "completed") {
          onCompleted?.(res);
          return;
        }
        if (res.status === "error" || res.status === "not_found") {
          return;
        }
        timer = setTimeout(poll, 1100);
      } catch (err) {
        if (!active) return;
        setStatus({
          status: "error",
          percent: 0,
          message: err instanceof Error ? err.message : "Gagal memeriksa status proses.",
        });
      }
    };

    poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [taskId, onCompleted]);

  useEffect(() => {
    if (!taskId) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && (status.status === "completed" || status.status === "error" || status.status === "not_found")) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [taskId, status.status, onClose]);

  if (!taskId) return null;

  const isDone = status.status === "completed";
  const isError = status.status === "error" || status.status === "not_found";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="task-modal-title"
    >
      <div className="w-full max-w-md bg-white border border-[#dce1e8] rounded-lg p-6 shadow-lg">
        <h2 id="task-modal-title" className="text-base font-bold text-[#12285a] mb-1">
          {title}
        </h2>
        <p className="text-sm text-[#475569] mb-4">{status.message}</p>

        <div className="w-full h-2.5 bg-slate-200 rounded-sm overflow-hidden mb-2">
          <div
            className={`h-full transition-all duration-300 ${
              isError ? "bg-red-700" : isDone ? "bg-emerald-700" : "bg-[#1d4ed8]"
            }`}
            style={{ width: `${Math.max(0, Math.min(100, status.percent || 0))}%` }}
          />
        </div>

        <div className="flex items-center justify-between text-xs font-mono-num text-[#526071] mb-5">
          <span>
            Status:{" "}
            {isDone
              ? "Selesai"
              : isError
              ? "Gagal"
              : "Sedang diproses"}
          </span>
          <span>{status.percent || 0}%</span>
        </div>

        {(isDone || isError) && (
          <div className="flex justify-end">
            <button
              type="button"
              onClick={onClose}
              className="min-h-[40px] px-4 py-2 text-sm font-semibold rounded-md bg-[#12285a] text-white hover:bg-[#1d4ed8] transition-colors"
            >
              Tutup
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
