"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, KlasifikasiRun } from "@/lib/api";
import { ErrorPanel, LoadingPanel } from "@/components/StatePanels";
import { TaskProgressModal } from "@/components/TaskProgressModal";

interface StatusResponse {
  latest_run: KlasifikasiRun | null;
  total_reviews: number;
}

export default function ProsesKlasifikasiPage() {
  const router = useRouter();
  const [data, setData] = useState<StatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const loadStatus = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<StatusResponse>("/api/klasifikasi/status");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat status klasifikasi.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  const handleMulai = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiFetch<{ task_id: string }>("/api/klasifikasi/mulai-klasifikasi", {
        method: "POST",
      });
      setActiveTaskId(res.task_id);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Gagal memulai klasifikasi.");
    } finally {
      setBusy(false);
    }
  };

  const run = data?.latest_run;
  const step1Done = Boolean(run);
  const step2Done = run?.status === "model_terlatih" || run?.status === "selesai";
  const step3Done = run?.status === "selesai";

  return (
    <AppShell adminOnly>
      <div className="mb-6">
        <p className="text-xs font-bold tracking-wider uppercase text-[#1d4ed8] mb-1">
          Eksekusi Pipeline
        </p>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#12285a]">
          Proses Klasifikasi SVM
        </h1>
        <p className="text-sm text-[#475569] mt-1">
          Pantau kesiapan tahapan pipeline sebelum menjalankan pengujian, 10-Fold Cross-Validation, dan pembuatan Word Cloud.
        </p>
      </div>

      {notice && (
        <div
          role="alert"
          className="mb-5 p-3.5 rounded-md border border-red-200 bg-red-50 text-sm text-red-900"
        >
          {notice}
        </div>
      )}

      {loading ? (
        <LoadingPanel message="Memeriksa status pipeline klasifikasi..." />
      ) : error ? (
        <ErrorPanel message={error} onRetry={loadStatus} />
      ) : (
        <div className="space-y-6">
          {/* 3-Step Pipeline Tracker */}
          <section className="bg-white border border-[#dce1e8] rounded-lg p-6">
            <h2 className="text-sm font-bold text-[#0f172a] mb-5">Status Tahapan Pipeline</h2>
            <ol className="grid grid-cols-1 md:grid-cols-3 gap-4 list-none m-0 p-0">
              <li
                className={`p-4 rounded-lg border ${
                  step1Done
                    ? "border-emerald-200 bg-emerald-50/60"
                    : "border-[#dce1e8] bg-[#f9fafb]"
                }`}
              >
                <div className="text-xs font-mono-num font-bold uppercase text-[#526071] mb-1">
                  Tahap 1: {step1Done ? "Selesai" : "Belum"}
                </div>
                <div className="text-base font-bold text-[#12285a] mb-1">
                  Preprocessing &amp; Split 80:20
                </div>
                <p className="text-xs text-[#475569] mb-3">
                  Pembersihan teks Sastrawi dan pembagian stratified data latih serta uji.
                </p>
                <Link
                  href="/reviews"
                  className="text-xs font-semibold text-[#1d4ed8] hover:underline"
                >
                  Buka Data Ulasan
                </Link>
              </li>

              <li
                className={`p-4 rounded-lg border ${
                  step2Done
                    ? "border-emerald-200 bg-emerald-50/60"
                    : "border-[#dce1e8] bg-[#f9fafb]"
                }`}
              >
                <div className="text-xs font-mono-num font-bold uppercase text-[#526071] mb-1">
                  Tahap 2: {step2Done ? "Selesai" : "Menunggu"}
                </div>
                <div className="text-base font-bold text-[#12285a] mb-1">
                  Pelatihan Model Linear SVM
                </div>
                <p className="text-xs text-[#475569] mb-3">
                  Fitting TF-IDF (max_features=3000) dan pelatihan SVC linear pada data latih.
                </p>
                <Link
                  href="/klasifikasi/training"
                  className="text-xs font-semibold text-[#1d4ed8] hover:underline"
                >
                  Buka Data Training
                </Link>
              </li>

              <li
                className={`p-4 rounded-lg border ${
                  step3Done
                    ? "border-emerald-200 bg-emerald-50/60"
                    : "border-[#dce1e8] bg-[#f9fafb]"
                }`}
              >
                <div className="text-xs font-mono-num font-bold uppercase text-[#526071] mb-1">
                  Tahap 3: {step3Done ? "Selesai" : "Siap Dijalankan"}
                </div>
                <div className="text-base font-bold text-[#12285a] mb-1">
                  Pengujian, 10-Fold CV &amp; Word Cloud
                </div>
                <p className="text-xs text-[#475569] mb-3">
                  Prediksi data uji, hitung confusion matrix, evaluasi kelas, dan pembaruan dashboard.
                </p>
                {step3Done && (
                  <Link
                    href="/klasifikasi/hasil"
                    className="text-xs font-semibold text-[#1d4ed8] hover:underline"
                  >
                    Lihat Hasil Klasifikasi
                  </Link>
                )}
              </li>
            </ol>
          </section>

          {/* Action Panel */}
          <section className="bg-white border border-[#dce1e8] rounded-lg p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-bold text-[#12285a] mb-1">
                Eksekusi Pengujian &amp; Evaluasi Model
              </h2>
              <p className="text-sm text-[#475569]">
                {run
                  ? `Run aktif: #${run.id} (Seed ${run.seed}, file model: ${run.model_file || "belum dilatih"}).`
                  : "Belum ada run klasifikasi. Jalankan Proses Data terlebih dahulu."}
              </p>
            </div>

            <button
              type="button"
              disabled={busy || !step2Done}
              onClick={handleMulai}
              className="min-h-[44px] px-5 py-2.5 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af] disabled:opacity-50 transition-colors"
            >
              3. Mulai Klasifikasi &amp; Evaluasi
            </button>
          </section>
        </div>
      )}

      <TaskProgressModal
        taskId={activeTaskId}
        title="Menjalankan Klasifikasi, 10-Fold CV &amp; Word Cloud"
        onClose={() => {
          setActiveTaskId(null);
          loadStatus();
        }}
        onCompleted={() => {
          setTimeout(() => {
            setActiveTaskId(null);
            router.push("/klasifikasi/hasil");
          }, 900);
        }}
      />
    </AppShell>
  );
}
