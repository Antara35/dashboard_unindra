"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, KlasifikasiRun, PaginationInfo, ReviewItem } from "@/lib/api";
import {
  EmptyPanel,
  ErrorPanel,
  LoadingPanel,
  SentimentBadge,
} from "@/components/StatePanels";
import { TaskProgressModal } from "@/components/TaskProgressModal";

interface ReviewsResponse {
  items: ReviewItem[];
  pagination: PaginationInfo;
  summary: {
    total_reviews: number;
    total_kampus_a: number;
    total_kampus_b: number;
    total_clean: number;
  };
  latest_run: KlasifikasiRun | null;
}

export default function ReviewsPage() {
  const [data, setData] = useState<ReviewsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [kampus, setKampus] = useState("");
  const [label, setLabel] = useState("");

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadKampus, setUploadKampus] = useState("Kampus A");
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  const loadReviews = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ page: String(page), per_page: "20" });
      if (search.trim()) params.set("search", search.trim());
      if (kampus) params.set("kampus", kampus);
      if (label) params.set("label", label);
      const res = await apiFetch<ReviewsResponse>(`/api/reviews?${params.toString()}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat data ulasan.");
    } finally {
      setLoading(false);
    }
  }, [page, search, kampus, label]);

  useEffect(() => {
    loadReviews();
  }, [loadReviews]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile) {
      setNotice({ type: "error", text: "Silakan pilih file CSV terlebih dahulu." });
      return;
    }
    setBusyAction("upload");
    setNotice(null);
    try {
      const formData = new FormData();
      formData.append("file", uploadFile);
      formData.append("kampus", uploadKampus);
      const res = await apiFetch<{ message: string }>("/api/reviews/upload", {
        method: "POST",
        body: formData,
      });
      setNotice({ type: "success", text: res.message });
      setUploadFile(null);
      setPage(1);
      await loadReviews();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Upload CSV gagal." });
    } finally {
      setBusyAction(null);
    }
  };

  const handleImportReferensi = async () => {
    setBusyAction("referensi");
    setNotice(null);
    try {
      const res = await apiFetch<{ message: string }>("/api/reviews/import-referensi", {
        method: "POST",
      });
      setNotice({ type: "success", text: res.message });
      setPage(1);
      await loadReviews();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Impor referensi gagal." });
    } finally {
      setBusyAction(null);
    }
  };

  const handleProsesData = async () => {
    setBusyAction("proses");
    setNotice(null);
    try {
      const res = await apiFetch<{ task_id: string }>("/api/reviews/proses-data", {
        method: "POST",
      });
      setActiveTaskId(res.task_id);
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Gagal memulai proses data." });
    } finally {
      setBusyAction(null);
    }
  };

  const handleDeleteOne = async (id: number) => {
    try {
      await apiFetch(`/api/reviews/${id}`, { method: "DELETE" });
      await loadReviews();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Gagal menghapus ulasan." });
    }
  };

  const handleDeleteAll = async () => {
    if (!window.confirm("Hapus seluruh data ulasan dan riwayat klasifikasi?")) return;
    setBusyAction("delete-all");
    try {
      const res = await apiFetch<{ message: string }>("/api/reviews", { method: "DELETE" });
      setNotice({ type: "success", text: res.message });
      setPage(1);
      await loadReviews();
    } catch (err) {
      setNotice({ type: "error", text: err instanceof Error ? err.message : "Gagal menghapus semua data." });
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <AppShell adminOnly>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold tracking-wider uppercase text-[#1d4ed8] mb-1">
            Manajemen Dataset
          </p>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#12285a]">
            Data Ulasan Google Maps
          </h1>
          <p className="text-sm text-[#475569] mt-1">
            Unggah dataset CSV, impor dataset referensi, lalu jalankan preprocessing teks dan split 80:20.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busyAction !== null}
            onClick={handleImportReferensi}
            className="min-h-[44px] px-4 py-2 text-sm font-semibold rounded-md border border-[#dce1e8] bg-white text-[#12285a] hover:bg-slate-100 disabled:opacity-60"
          >
            {busyAction === "referensi" ? "Mengimpor..." : "Impor Dataset Referensi"}
          </button>
          <button
            type="button"
            disabled={busyAction !== null}
            onClick={handleProsesData}
            className="min-h-[44px] px-4 py-2 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af] disabled:opacity-60"
          >
            1. Proses Data &amp; Split 80:20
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

      {/* Summary Cards */}
      {data && (
        <section className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Total Ulasan</div>
            <div className="text-2xl font-extrabold font-mono-num text-[#12285a] mt-1">
              {data.summary.total_reviews.toLocaleString("id-ID")}
            </div>
          </div>
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Kampus A</div>
            <div className="text-2xl font-extrabold font-mono-num text-[#0f172a] mt-1">
              {data.summary.total_kampus_a.toLocaleString("id-ID")}
            </div>
          </div>
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Kampus B</div>
            <div className="text-2xl font-extrabold font-mono-num text-[#0f172a] mt-1">
              {data.summary.total_kampus_b.toLocaleString("id-ID")}
            </div>
          </div>
          <div className="bg-white border border-[#dce1e8] rounded-lg p-4">
            <div className="text-xs font-semibold uppercase text-[#526071]">Sudah Preprocessing</div>
            <div className="text-2xl font-extrabold font-mono-num text-emerald-800 mt-1">
              {data.summary.total_clean.toLocaleString("id-ID")}
            </div>
          </div>
        </section>
      )}

      {/* Upload CSV Form */}
      <section className="bg-white border border-[#dce1e8] rounded-lg p-5 mb-6">
        <h2 className="text-sm font-bold text-[#0f172a] mb-3">Unggah File CSV Ulasan</h2>
        <form onSubmit={handleUpload} className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
          <div className="md:col-span-6">
            <label htmlFor="csv-file" className="block text-xs font-semibold text-[#334155] mb-1">
              File CSV (kolom wajib: text atau ulasan_asli)
            </label>
            <input
              id="csv-file"
              type="file"
              accept=".csv"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              className="w-full min-h-[40px] px-3 py-1.5 text-sm rounded-md border border-[#dce1e8] bg-white"
            />
          </div>
          <div className="md:col-span-3">
            <label htmlFor="csv-kampus" className="block text-xs font-semibold text-[#334155] mb-1">
              Asal Kampus
            </label>
            <select
              id="csv-kampus"
              value={uploadKampus}
              onChange={(e) => setUploadKampus(e.target.value)}
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            >
              <option value="Kampus A">Kampus A</option>
              <option value="Kampus B">Kampus B</option>
            </select>
          </div>
          <div className="md:col-span-3">
            <button
              type="submit"
              disabled={busyAction !== null}
              className="w-full min-h-[40px] px-4 text-sm font-semibold rounded-md bg-[#12285a] text-white hover:bg-[#1d4ed8] disabled:opacity-60"
            >
              {busyAction === "upload" ? "Mengunggah..." : "Unggah CSV"}
            </button>
          </div>
        </form>
      </section>

      {/* Filter & Search */}
      <section className="bg-white border border-[#dce1e8] rounded-lg p-4 mb-5 flex flex-wrap gap-3 items-end justify-between">
        <div className="flex flex-wrap gap-3 flex-1">
          <div className="min-w-[200px] flex-1">
            <label htmlFor="rev-search" className="block text-xs font-semibold text-[#334155] mb-1">
              Cari Nama / Ulasan
            </label>
            <input
              id="rev-search"
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Ketik kata kunci..."
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8]"
            />
          </div>
          <div>
            <label htmlFor="rev-kampus" className="block text-xs font-semibold text-[#334155] mb-1">
              Kampus
            </label>
            <select
              id="rev-kampus"
              value={kampus}
              onChange={(e) => {
                setKampus(e.target.value);
                setPage(1);
              }}
              className="min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            >
              <option value="">Semua</option>
              <option value="Kampus A">Kampus A</option>
              <option value="Kampus B">Kampus B</option>
            </select>
          </div>
          <div>
            <label htmlFor="rev-label" className="block text-xs font-semibold text-[#334155] mb-1">
              Label Aktual
            </label>
            <select
              id="rev-label"
              value={label}
              onChange={(e) => {
                setLabel(e.target.value);
                setPage(1);
              }}
              className="min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            >
              <option value="">Semua</option>
              <option value="Positif">Positif</option>
              <option value="Netral">Netral</option>
              <option value="Negatif">Negatif</option>
            </select>
          </div>
        </div>

        <button
          type="button"
          onClick={handleDeleteAll}
          disabled={busyAction !== null}
          className="min-h-[40px] px-3.5 text-xs font-semibold rounded-md border border-red-200 bg-red-50 text-red-800 hover:bg-red-100 disabled:opacity-60"
        >
          Hapus Semua Data
        </button>
      </section>

      {loading ? (
        <LoadingPanel message="Memuat tabel ulasan..." />
      ) : error ? (
        <ErrorPanel message={error} onRetry={loadReviews} />
      ) : !data || data.items.length === 0 ? (
        <EmptyPanel
          title="Belum Ada Data Ulasan"
          description="Unggah file CSV atau klik tombol Impor Dataset Referensi untuk mengisi dataset awal."
        />
      ) : (
        <section className="bg-white border border-[#dce1e8] rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[#f9fafb] border-b border-[#dce1e8] text-xs uppercase tracking-wider text-[#526071]">
                  <th className="py-3 px-4">ID</th>
                  <th className="py-3 px-4">Pengulas</th>
                  <th className="py-3 px-4">Kampus</th>
                  <th className="py-3 px-4">Rating</th>
                  <th className="py-3 px-4">Ulasan Asli</th>
                  <th className="py-3 px-4">Label</th>
                  <th className="py-3 px-4 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#eef1f5] text-sm">
                {data.items.map((r) => (
                  <tr key={r.id} className="hover:bg-[#f9fafb]">
                    <td className="py-3 px-4 font-mono-num text-xs text-[#526071]">{r.id}</td>
                    <td className="py-3 px-4 font-medium text-[#0f172a] whitespace-nowrap">
                      {r.nama || "Anonim"}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap text-[#475569]">{r.kampus}</td>
                    <td className="py-3 px-4 font-mono-num whitespace-nowrap">{r.rating}</td>
                    <td className="py-3 px-4 text-[#334155] max-w-md">{r.ulasan_asli}</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <SentimentBadge value={r.label} />
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => handleDeleteOne(r.id)}
                        className="min-h-[36px] px-2.5 text-xs font-semibold rounded border border-red-200 text-red-800 hover:bg-red-50"
                      >
                        Hapus
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="px-4 py-3 border-t border-[#dce1e8] bg-[#f9fafb] flex items-center justify-between text-xs text-[#475569]">
            <span className="font-mono-num">
              Halaman {data.pagination.page} dari {Math.max(1, data.pagination.pages)} (Total{" "}
              {data.pagination.total} baris)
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
        title="Proses Preprocessing &amp; Stratified Split"
        onClose={() => {
          setActiveTaskId(null);
          loadReviews();
        }}
      />
    </AppShell>
  );
}
