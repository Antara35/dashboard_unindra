"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, KlasifikasiRun } from "@/lib/api";
import { EmptyPanel, ErrorPanel, LoadingPanel } from "@/components/StatePanels";

interface LaporanItem {
  id: number;
  klasifikasi_id: number;
  nama_file: string;
  created_at: string | null;
  download_url: string;
}

interface LaporanResponse {
  latest_run: KlasifikasiRun | null;
  total_reviews: number;
  can_print: boolean;
  items: LaporanItem[];
}

export default function LaporanPage() {
  const [data, setData] = useState<LaporanResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [printingId, setPrintingId] = useState<number | null>(null);

  // Filter khusus Laporan 1
  const [kampus, setKampus] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const loadLaporan = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<LaporanResponse>("/api/laporan");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat daftar laporan.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadLaporan();
  }, [loadLaporan]);

  const handleCetak = async (jenis: number) => {
    setPrintingId(jenis);
    setNotice(null);
    try {
      const body =
        jenis === 1 ? { kampus, start_date: startDate, end_date: endDate } : {};
      const res = await apiFetch<{ message: string }>(`/api/laporan/cetak/${jenis}`, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setNotice({ type: "success", text: res.message });
      await loadLaporan();
    } catch (err) {
      setNotice({
        type: "error",
        text: err instanceof Error ? err.message : `Gagal mencetak Laporan ${jenis}.`,
      });
    } finally {
      setPrintingId(null);
    }
  };

  return (
    <AppShell adminOnly>
      <div className="mb-6">
        <p className="text-xs font-bold tracking-wider uppercase text-[#1d4ed8] mb-1">
          Dokumen Resmi
        </p>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#12285a]">
          Cetak Laporan PDF
        </h1>
        <p className="text-sm text-[#475569] mt-1">
          Buat 4 jenis laporan resmi berformat PDF menggunakan backend Python ReportLab dan unduh riwayatnya.
        </p>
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

      {loading ? (
        <LoadingPanel message="Memuat modul laporan..." />
      ) : error ? (
        <ErrorPanel message={error} onRetry={loadLaporan} />
      ) : (
        <div className="space-y-6">
          {/* Laporan 1 (dengan filter) */}
          <section className="bg-white border border-[#dce1e8] rounded-lg p-6">
            <div className="flex flex-wrap items-start justify-between gap-4 mb-4">
              <div>
                <h2 className="text-base font-bold text-[#12285a]">
                  Laporan 1: Ringkasan Data Ulasan &amp; Sentimen
                </h2>
                <p className="text-sm text-[#475569]">
                  Mencetak distribusi sentimen, rating bintang, dan sampel ulasan berdasarkan filter kampus dan tanggal.
                </p>
              </div>
              <button
                type="button"
                disabled={printingId !== null}
                onClick={() => handleCetak(1)}
                className="min-h-[44px] px-4 py-2 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af] disabled:opacity-60"
              >
                {printingId === 1 ? "Mencetak PDF..." : "Cetak Laporan 1"}
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label htmlFor="lap-kampus" className="block text-xs font-semibold text-[#334155] mb-1">
                  Filter Kampus
                </label>
                <select
                  id="lap-kampus"
                  value={kampus}
                  onChange={(e) => setKampus(e.target.value)}
                  className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
                >
                  <option value="">Semua Kampus (A &amp; B)</option>
                  <option value="Kampus A">Kampus A</option>
                  <option value="Kampus B">Kampus B</option>
                </select>
              </div>
              <div>
                <label htmlFor="lap-start" className="block text-xs font-semibold text-[#334155] mb-1">
                  Tanggal Mulai
                </label>
                <input
                  id="lap-start"
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8]"
                />
              </div>
              <div>
                <label htmlFor="lap-end" className="block text-xs font-semibold text-[#334155] mb-1">
                  Tanggal Akhir
                </label>
                <input
                  id="lap-end"
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8]"
                />
              </div>
            </div>
          </section>

          {/* Laporan 2, 3, 4 */}
          <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              {
                id: 2,
                title: "Laporan 2: Evaluasi Model SVM",
                desc: "Confusion matrix 3x3, akurasi uji, serta tabel precision, recall, dan F1-score tiap kelas.",
              },
              {
                id: 3,
                title: "Laporan 3: 10-Fold Cross-Validation",
                desc: "Hasil validasi silang 10 lipatan terstratifikasi beserta rata-rata akurasi dan F1.",
              },
              {
                id: 4,
                title: "Laporan 4: Komprehensif",
                desc: "Dokumen lengkap gabungan ringkasan sentimen, evaluasi model, confusion matrix, dan top-5 TF-IDF.",
              },
            ].map((item) => (
              <div
                key={item.id}
                className="bg-white border border-[#dce1e8] rounded-lg p-5 flex flex-col justify-between"
              >
                <div className="mb-4">
                  <h2 className="text-sm font-bold text-[#12285a] mb-1.5">{item.title}</h2>
                  <p className="text-xs text-[#475569] leading-relaxed">{item.desc}</p>
                </div>
                <button
                  type="button"
                  disabled={!data?.can_print || printingId !== null}
                  onClick={() => handleCetak(item.id)}
                  className="w-full min-h-[42px] px-4 py-2 text-sm font-semibold rounded-md bg-[#12285a] text-white hover:bg-[#1d4ed8] disabled:opacity-50"
                >
                  {printingId === item.id ? "Mencetak PDF..." : `Cetak Laporan ${item.id}`}
                </button>
              </div>
            ))}
          </section>

          {/* Riwayat Laporan */}
          <section className="bg-white border border-[#dce1e8] rounded-lg overflow-hidden">
            <div className="px-5 py-4 border-b border-[#dce1e8]">
              <h2 className="text-sm font-bold text-[#0f172a]">Riwayat Laporan Tersimpan</h2>
            </div>

            {!data || data.items.length === 0 ? (
              <div className="p-6">
                <EmptyPanel
                  title="Belum Ada Riwayat Laporan"
                  description="Klik salah satu tombol cetak di atas untuk menghasilkan file PDF."
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-[#f9fafb] border-b border-[#dce1e8] text-xs uppercase text-[#526071]">
                      <th className="py-3 px-4">Nama File</th>
                      <th className="py-3 px-4">Run ID</th>
                      <th className="py-3 px-4">Waktu Cetak</th>
                      <th className="py-3 px-4 text-right">Unduh</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#eef1f5] text-sm">
                    {data.items.map((lap) => (
                      <tr key={lap.id} className="hover:bg-[#f9fafb]">
                        <td className="py-3 px-4 font-mono-num text-xs text-[#0f172a]">
                          {lap.nama_file}
                        </td>
                        <td className="py-3 px-4 font-mono-num text-xs text-[#526071]">
                          #{lap.klasifikasi_id}
                        </td>
                        <td className="py-3 px-4 font-mono-num text-xs text-[#526071]">
                          {lap.created_at
                            ? new Date(lap.created_at).toLocaleString("id-ID")
                            : "-"}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <a
                            href={lap.download_url}
                            className="inline-flex items-center justify-center min-h-[36px] px-3 text-xs font-semibold rounded-md border border-[#1d4ed8] text-[#1d4ed8] hover:bg-[#eef4ff]"
                          >
                            Unduh PDF
                          </a>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </AppShell>
  );
}
