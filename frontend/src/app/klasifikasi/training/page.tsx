"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, KlasifikasiRun, PaginationInfo } from "@/lib/api";
import {
  EmptyPanel,
  ErrorPanel,
  LoadingPanel,
  SentimentBadge,
} from "@/components/StatePanels";
import { TaskProgressModal } from "@/components/TaskProgressModal";

interface SubsetItem {
  id: number;
  nama: string | null;
  kampus: string;
  rating: number;
  ulasan_asli: string;
  ulasan_bersih: string | null;
  label_aktual: string | null;
  label_prediksi: string | null;
}

interface SubsetResponse {
  latest_run: KlasifikasiRun | null;
  items: SubsetItem[];
  pagination: PaginationInfo;
  total_subset: number;
  total_reviews: number;
  ratio_pct: number;
  distribution: { Positif: number; Netral: number; Negatif: number };
}

export default function DataTrainingPage() {
  const [data, setData] = useState<SubsetResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page: String(page), per_page: "20" });
      if (search.trim()) params.set("search", search.trim());
      const res = await apiFetch<SubsetResponse>(`/api/klasifikasi/training?${params.toString()}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat data training.");
    } finally {
      setLoading(false);
    }
  }, [page, search]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleBagiUlang = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiFetch<{ message: string }>("/api/klasifikasi/bagi-ulang-data", {
        method: "POST",
      });
      setNotice({ type: "success", text: res.message });
      setPage(1);
      await loadData();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Gagal membagi ulang data." });
    } finally {
      setBusy(false);
    }
  };

  const handleLatihModel = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await apiFetch<{ task_id: string }>("/api/klasifikasi/latih-model", {
        method: "POST",
      });
      setActiveTaskId(res.task_id);
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Gagal melatih model." });
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell adminOnly>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold tracking-wider uppercase text-[#1d4ed8] mb-1">
            Klasifikasi SVM
          </p>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#12285a]">
            Data Training (80%)
          </h1>
          <p className="text-sm text-[#475569] mt-1">
            Subset ulasan untuk fitting TF-IDF dan pelatihan model Linear SVM.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={handleBagiUlang}
            className="min-h-[44px] px-4 py-2 text-sm font-semibold rounded-md border border-[#dce1e8] bg-white text-[#12285a] hover:bg-slate-100 disabled:opacity-60"
          >
            Bagi Ulang Data (Seed Acak)
          </button>
          <button
            type="button"
            disabled={busy || !data?.latest_run}
            onClick={handleLatihModel}
            className="min-h-[44px] px-4 py-2 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af] disabled:opacity-60"
          >
            2. Latih Model SVM
          </button>
        </div>
      </div>

      {notice && (
        <div
          role={notice.type === "error" ? "alert" : "status"}
          className={`mb-5 p-3.5 rounded-md border text-sm ${
            notice.type === "error"
              ? "border-red-200 bg-red-50 text-red-900"
              : "border-emerald-200 bg-emerald-50 text-emerald-900"
          }`}
        >
          {notice.text}
        </div>
      )}

      {data && (
        <section className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Total Data Latih</div>
            <div className="text-2xl font-extrabold font-mono-num text-[#12285a] mt-1">
              {data.total_subset.toLocaleString("id-ID")} ({data.ratio_pct}%)
            </div>
          </div>
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Positif</div>
            <div className="text-2xl font-extrabold font-mono-num text-emerald-800 mt-1">
              {data.distribution.Positif}
            </div>
          </div>
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Netral</div>
            <div className="text-2xl font-extrabold font-mono-num text-amber-800 mt-1">
              {data.distribution.Netral}
            </div>
          </div>
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Negatif</div>
            <div className="text-2xl font-extrabold font-mono-num text-red-800 mt-1">
              {data.distribution.Negatif}
            </div>
          </div>
        </section>
      )}

      <div className="bg-white border border-[#dce1e8] rounded-lg p-4 mb-5">
        <label htmlFor="train-search" className="block text-xs font-semibold text-[#334155] mb-1">
          Cari Data Training
        </label>
        <input
          id="train-search"
          type="search"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          placeholder="Cari nama pengulas atau teks ulasan..."
          className="w-full max-w-md min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8]"
        />
      </div>

      {loading ? (
        <LoadingPanel message="Memuat data training..." />
      ) : error ? (
        <ErrorPanel message={error} onRetry={loadData} />
      ) : !data || data.items.length === 0 ? (
        <EmptyPanel
          title="Data Training Belum Tersedia"
          description="Jalankan Proses Data di halaman Data Ulasan terlebih dahulu untuk membagi dataset menjadi data latih dan data uji."
        />
      ) : (
        <section className="bg-white border border-[#dce1e8] rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[#f9fafb] border-b border-[#dce1e8] text-xs uppercase tracking-wider text-[#526071]">
                  <th className="py-3 px-4">ID</th>
                  <th className="py-3 px-4">Pengulas</th>
                  <th className="py-3 px-4">Ulasan Bersih</th>
                  <th className="py-3 px-4">Label Aktual</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#eef1f5] text-sm">
                {data.items.map((item) => (
                  <tr key={item.id} className="hover:bg-[#f9fafb]">
                    <td className="py-3 px-4 font-mono-num text-xs text-[#526071]">{item.id}</td>
                    <td className="py-3 px-4 font-medium whitespace-nowrap">{item.nama || "Anonim"}</td>
                    <td className="py-3 px-4 text-[#334155] max-w-xl">
                      {item.ulasan_bersih || item.ulasan_asli}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <SentimentBadge value={item.label_aktual} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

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
        </section>
      )}

      <TaskProgressModal
        taskId={activeTaskId}
        title="Pelatihan Model TF-IDF + Linear SVM"
        onClose={() => {
          setActiveTaskId(null);
          loadData();
        }}
      />
    </AppShell>
  );
}
