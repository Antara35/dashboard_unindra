"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { apiFetch, KlasifikasiRun, PaginationInfo } from "@/lib/api";
import {
  EmptyPanel,
  ErrorPanel,
  LoadingPanel,
  SentimentBadge,
} from "@/components/StatePanels";

interface HasilResponse {
  has_results: boolean;
  latest_run: KlasifikasiRun | null;
  evaluasi_kelas?: {
    kelas: string;
    precision: number;
    recall: number;
    f1: number;
    support: number;
  }[];
  confusion_matrix?: number[][];
  top_terms?: { kata: string; bobot: number }[];
  items?: {
    id: number;
    nama: string | null;
    kampus: string;
    rating: number;
    ulasan_asli: string;
    label_aktual: string | null;
    label_prediksi: string | null;
    is_correct: boolean;
  }[];
  pagination?: PaginationInfo;
}

const CM_LABELS = ["Negatif", "Netral", "Positif"];

export default function HasilKlasifikasiPage() {
  const [data, setData] = useState<HasilResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");

  const loadHasil = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page: String(page), per_page: "20" });
      if (search.trim()) params.set("search", search.trim());
      const res = await apiFetch<HasilResponse>(`/api/klasifikasi/hasil?${params.toString()}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat hasil klasifikasi.");
    } finally {
      setLoading(false);
    }
  }, [page, search]);

  useEffect(() => {
    loadHasil();
  }, [loadHasil]);

  const pct = (v: number | null | undefined) =>
    v != null ? `${(v * 100).toFixed(2)}%` : "-";

  return (
    <AppShell adminOnly>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold tracking-wider uppercase text-[#1d4ed8] mb-1">
            Evaluasi Model
          </p>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#12285a]">
            Hasil Klasifikasi &amp; Metrik Evaluasi
          </h1>
          <p className="text-sm text-[#475569] mt-1">
            Ringkasan performa Linear SVM pada data uji (20%) dan 10-Fold Stratified Cross-Validation.
          </p>
        </div>

        <Link
          href="/laporan"
          className="inline-flex items-center justify-center min-h-[44px] px-4 py-2 text-sm font-semibold rounded-md bg-[#12285a] text-white hover:bg-[#1d4ed8]"
        >
          Cetak Laporan PDF
        </Link>
      </div>

      {loading ? (
        <LoadingPanel message="Memuat metrik evaluasi..." />
      ) : error ? (
        <ErrorPanel message={error} onRetry={loadHasil} />
      ) : !data?.has_results || !data.latest_run ? (
        <EmptyPanel
          title="Hasil Klasifikasi Belum Tersedia"
          description="Selesaikan tahap Mulai Klasifikasi terlebih dahulu untuk melihat metrik evaluasi dan confusion matrix."
          action={
            <Link
              href="/klasifikasi/proses"
              className="inline-flex items-center justify-center min-h-[44px] px-5 py-2 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af]"
            >
              Ke Proses Klasifikasi
            </Link>
          }
        />
      ) : (
        <div className="space-y-6">
          {/* Metric Strip */}
          <section className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="col-span-2 lg:col-span-1 bg-[#12285a] text-white rounded-lg p-5">
              <div className="text-xs font-semibold uppercase text-blue-200">Test Accuracy</div>
              <div className="text-3xl font-extrabold font-mono-num mt-1">
                {pct(data.latest_run.accuracy)}
              </div>
            </div>
            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase text-[#526071]">10-Fold CV</div>
              <div className="text-2xl font-extrabold font-mono-num text-[#1d4ed8] mt-1">
                {pct(data.latest_run.cv_accuracy)}
              </div>
            </div>
            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase text-[#526071]">Macro Precision</div>
              <div className="text-2xl font-extrabold font-mono-num text-[#0f172a] mt-1">
                {pct(data.latest_run.macro_precision)}
              </div>
            </div>
            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase text-[#526071]">Macro Recall</div>
              <div className="text-2xl font-extrabold font-mono-num text-[#0f172a] mt-1">
                {pct(data.latest_run.macro_recall)}
              </div>
            </div>
            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase text-[#526071]">Macro F1-Score</div>
              <div className="text-2xl font-extrabold font-mono-num text-emerald-800 mt-1">
                {pct(data.latest_run.macro_f1)}
              </div>
            </div>
          </section>

          {/* Confusion Matrix & Per-Class Metrics */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-5 bg-white border border-[#dce1e8] rounded-lg p-5">
              <h2 className="text-sm font-bold text-[#0f172a] mb-3">
                Confusion Matrix (Baris: Aktual, Kolom: Prediksi)
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-center border-collapse text-sm">
                  <thead>
                    <tr className="bg-[#f9fafb] text-xs uppercase text-[#526071]">
                      <th className="p-2.5 border border-[#dce1e8]">Aktual \ Pred</th>
                      {CM_LABELS.map((l) => (
                        <th key={l} className="p-2.5 border border-[#dce1e8]">
                          {l}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {(data.confusion_matrix || []).map((row, ri) => (
                      <tr key={CM_LABELS[ri] || ri}>
                        <th className="p-2.5 border border-[#dce1e8] bg-[#f9fafb] text-xs font-semibold text-[#334155]">
                          {CM_LABELS[ri]}
                        </th>
                        {row.map((val, ci) => (
                          <td
                            key={ci}
                            className={`p-3 border border-[#dce1e8] font-mono-num font-bold ${
                              ri === ci
                                ? "bg-[#eef4ff] text-[#12285a]"
                                : "bg-white text-[#475569]"
                            }`}
                          >
                            {val}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="lg:col-span-7 bg-white border border-[#dce1e8] rounded-lg p-5">
              <h2 className="text-sm font-bold text-[#0f172a] mb-3">
                Evaluasi Metrik per Kelas Sentimen
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-sm">
                  <thead>
                    <tr className="bg-[#f9fafb] border-b border-[#dce1e8] text-xs uppercase text-[#526071]">
                      <th className="py-2.5 px-3">Kelas</th>
                      <th className="py-2.5 px-3">Precision</th>
                      <th className="py-2.5 px-3">Recall</th>
                      <th className="py-2.5 px-3">F1-Score</th>
                      <th className="py-2.5 px-3">Support</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#eef1f5]">
                    {(data.evaluasi_kelas || []).map((e) => (
                      <tr key={e.kelas}>
                        <td className="py-2.5 px-3">
                          <SentimentBadge value={e.kelas} />
                        </td>
                        <td className="py-2.5 px-3 font-mono-num">{pct(e.precision)}</td>
                        <td className="py-2.5 px-3 font-mono-num">{pct(e.recall)}</td>
                        <td className="py-2.5 px-3 font-mono-num font-semibold">{pct(e.f1)}</td>
                        <td className="py-2.5 px-3 font-mono-num">{e.support}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* Test Predictions Table */}
          <section className="bg-white border border-[#dce1e8] rounded-lg overflow-hidden">
            <div className="p-4 border-b border-[#dce1e8] flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-sm font-bold text-[#0f172a]">
                Detail Prediksi Data Uji
              </h2>
              <input
                type="search"
                aria-label="Cari prediksi data uji"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Cari pengulas atau ulasan..."
                className="min-h-[38px] px-3 text-sm rounded-md border border-[#dce1e8] w-full sm:w-64"
              />
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-[#f9fafb] border-b border-[#dce1e8] text-xs uppercase text-[#526071]">
                    <th className="py-3 px-4">Pengulas</th>
                    <th className="py-3 px-4">Ulasan</th>
                    <th className="py-3 px-4">Aktual</th>
                    <th className="py-3 px-4">Prediksi</th>
                    <th className="py-3 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#eef1f5] text-sm">
                  {(data.items || []).map((item) => (
                    <tr key={item.id} className="hover:bg-[#f9fafb]">
                      <td className="py-3 px-4 font-medium whitespace-nowrap">
                        {item.nama || "Anonim"}
                      </td>
                      <td className="py-3 px-4 text-[#334155] max-w-md">{item.ulasan_asli}</td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <SentimentBadge value={item.label_aktual} />
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <SentimentBadge value={item.label_prediksi} />
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <span
                          className={`inline-block px-2 py-0.5 text-xs font-semibold rounded ${
                            item.is_correct
                              ? "bg-emerald-50 text-emerald-900 border border-emerald-200"
                              : "bg-red-50 text-red-900 border border-red-200"
                          }`}
                        >
                          {item.is_correct ? "Sesuai" : "Salah"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {data.pagination && (
              <div className="px-4 py-3 border-t border-[#dce1e8] bg-[#f9fafb] flex items-center justify-between text-xs text-[#475569]">
                <span className="font-mono-num">
                  Halaman {data.pagination.page} dari {Math.max(1, data.pagination.pages)}
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={!data.pagination.has_prev}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="min-h-[36px] px-3 rounded border border-[#dce1e8] bg-white font-semibold disabled:opacity-50"
                  >
                    Sebelumnya
                  </button>
                  <button
                    type="button"
                    disabled={!data.pagination.has_next}
                    onClick={() => setPage((p) => p + 1)}
                    className="min-h-[36px] px-3 rounded border border-[#dce1e8] bg-white font-semibold disabled:opacity-50"
                  >
                    Berikutnya
                  </button>
                </div>
              </div>
            )}
          </section>
        </div>
      )}
    </AppShell>
  );
}
