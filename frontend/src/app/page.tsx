"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/AppShell";
import { apiFetch, KlasifikasiRun, ReviewItem } from "@/lib/api";
import {
  EmptyPanel,
  ErrorPanel,
  LoadingPanel,
  SentimentBadge,
} from "@/components/StatePanels";
import { useAuth } from "@/components/AuthContext";

interface DashboardResponse {
  has_results: boolean;
  total_raw?: number;
  latest_run: KlasifikasiRun | null;
  kpi?: {
    total_reviews: number;
    avg_stars: number;
    positif: number;
    netral: number;
    negatif: number;
  };
  sentiment_chart?: { labels: string[]; counts: number[] };
  stars_chart?: { labels: string[]; counts: number[] };
  trend_chart?: { labels: string[]; counts: number[] };
  top_terms?: { kata: string; bobot: number }[];
  table_negatif?: ReviewItem[];
  table_terbaru?: ReviewItem[];
  wordcloud?: { positif: string | null; negatif: string | null };
}

const SENTIMENT_COLORS = ["#15803d", "#b45309", "#b91c1c"];

export default function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [kampus, setKampus] = useState("");
  const [sentiment, setSentiment] = useState("");
  const [stars, setStars] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [activeTab, setActiveTab] = useState<"negatif" | "terbaru">("negatif");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (kampus) params.set("kampus", kampus);
      if (sentiment) params.set("sentiment", sentiment);
      if (stars) params.set("stars", stars);
      if (startDate) params.set("start_date", startDate);
      if (endDate) params.set("end_date", endDate);
      const qs = params.toString();
      const res = await apiFetch<DashboardResponse>(`/api/dashboard${qs ? `?${qs}` : ""}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat data dashboard.");
    } finally {
      setLoading(false);
    }
  }, [kampus, sentiment, stars, startDate, endDate]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleReset = () => {
    setKampus("");
    setSentiment("");
    setStars("");
    setStartDate("");
    setEndDate("");
  };

  const sentimentSeries = data?.sentiment_chart
    ? data.sentiment_chart.labels.map((name, i) => ({
        name,
        value: data.sentiment_chart!.counts[i] || 0,
      }))
    : [];

  const starsSeries = data?.stars_chart
    ? data.stars_chart.labels.map((name, i) => ({
        name,
        jumlah: data.stars_chart!.counts[i] || 0,
      }))
    : [];

  const trendSeries = data?.trend_chart
    ? data.trend_chart.labels.map((periode, i) => ({
        periode,
        jumlah: data.trend_chart!.counts[i] || 0,
      }))
    : [];

  const activeRows =
    activeTab === "negatif" ? data?.table_negatif || [] : data?.table_terbaru || [];

  return (
    <AppShell>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold tracking-wider uppercase text-[#1d4ed8] mb-1">
            Ringkasan Analitik
          </p>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#12285a]">
            Dashboard Sentimen Ulasan UNINDRA
          </h1>
          <p className="text-sm text-[#475569] mt-1">
            Visualisasi prediksi Linear SVM pada ulasan Google Maps Kampus A dan Kampus B.
          </p>
        </div>

        {data?.latest_run && (
          <div className="text-xs font-mono-num bg-white border border-[#dce1e8] rounded-md px-3 py-2 text-[#334155]">
            Run #{data.latest_run.id} | Seed {data.latest_run.seed} | Status:{" "}
            <span className="font-semibold text-[#12285a]">{data.latest_run.status}</span>
          </div>
        )}
      </div>

      {/* Filter Bar */}
      <section
        aria-label="Filter data dashboard"
        className="bg-white border border-[#dce1e8] rounded-lg p-4 mb-6"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
          <div>
            <label htmlFor="f-kampus" className="block text-xs font-semibold text-[#334155] mb-1">
              Kampus
            </label>
            <select
              id="f-kampus"
              value={kampus}
              onChange={(e) => setKampus(e.target.value)}
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            >
              <option value="">Semua Kampus</option>
              <option value="Kampus A">Kampus A</option>
              <option value="Kampus B">Kampus B</option>
            </select>
          </div>

          <div>
            <label htmlFor="f-sentiment" className="block text-xs font-semibold text-[#334155] mb-1">
              Sentimen SVM
            </label>
            <select
              id="f-sentiment"
              value={sentiment}
              onChange={(e) => setSentiment(e.target.value)}
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            >
              <option value="">Semua Sentimen</option>
              <option value="Positif">Positif</option>
              <option value="Netral">Netral</option>
              <option value="Negatif">Negatif</option>
            </select>
          </div>

          <div>
            <label htmlFor="f-stars" className="block text-xs font-semibold text-[#334155] mb-1">
              Rating Bintang
            </label>
            <select
              id="f-stars"
              value={stars}
              onChange={(e) => setStars(e.target.value)}
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            >
              <option value="">Semua Rating</option>
              {[5, 4, 3, 2, 1].map((s) => (
                <option key={s} value={String(s)}>
                  Bintang {s}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="f-start" className="block text-xs font-semibold text-[#334155] mb-1">
              Dari Tanggal
            </label>
            <input
              id="f-start"
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            />
          </div>

          <div>
            <label htmlFor="f-end" className="block text-xs font-semibold text-[#334155] mb-1">
              Sampai Tanggal
            </label>
            <input
              id="f-end"
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full min-h-[40px] px-3 text-sm rounded-md border border-[#dce1e8] bg-white"
            />
          </div>

          <button
            type="button"
            onClick={handleReset}
            className="min-h-[40px] px-3 text-sm font-semibold rounded-md border border-[#dce1e8] bg-[#f9fafb] text-[#334155] hover:bg-slate-200/70 transition-colors"
          >
            Reset Filter
          </button>
        </div>
      </section>

      {loading ? (
        <LoadingPanel message="Memuat analitik sentimen..." />
      ) : error ? (
        <ErrorPanel message={error} onRetry={loadDashboard} />
      ) : !data?.has_results ? (
        <EmptyPanel
          title="Hasil Klasifikasi Belum Tersedia"
          description={`Saat ini terdapat ${data?.total_raw ?? 0} ulasan tersimpan di database. Jalankan alur Proses Data, Latih Model, dan Mulai Klasifikasi untuk menampilkan visualisasi sentimen.`}
          action={
            user?.is_admin ? (
              <Link
                href="/reviews"
                className="inline-flex items-center justify-center min-h-[44px] px-5 py-2 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af]"
              >
                Kelola Data Ulasan
              </Link>
            ) : undefined
          }
        />
      ) : (
        <div className="space-y-6">
          {/* Focal KPI Band */}
          <section aria-label="Ringkasan metrik utama" className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="col-span-2 lg:col-span-1 bg-[#12285a] text-white rounded-lg p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-blue-200 mb-1">
                Total Ulasan
              </div>
              <div className="text-3xl font-extrabold font-mono-num">
                {data.kpi?.total_reviews.toLocaleString("id-ID")}
              </div>
              <div className="text-xs text-blue-200 mt-1">
                Rata-rata rating: <span className="font-mono-num font-semibold text-white">{data.kpi?.avg_stars}</span> / 5
              </div>
            </div>

            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#526071] mb-1">
                Sentimen Positif
              </div>
              <div className="text-2xl font-extrabold font-mono-num text-emerald-800">
                {data.kpi?.positif.toLocaleString("id-ID")}
              </div>
            </div>

            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#526071] mb-1">
                Sentimen Netral
              </div>
              <div className="text-2xl font-extrabold font-mono-num text-amber-800">
                {data.kpi?.netral.toLocaleString("id-ID")}
              </div>
            </div>

            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#526071] mb-1">
                Sentimen Negatif
              </div>
              <div className="text-2xl font-extrabold font-mono-num text-red-800">
                {data.kpi?.negatif.toLocaleString("id-ID")}
              </div>
            </div>

            <div className="bg-white border border-[#dce1e8] rounded-lg p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#526071] mb-1">
                Akurasi Model
              </div>
              <div className="text-2xl font-extrabold font-mono-num text-[#1d4ed8]">
                {data.latest_run?.accuracy != null
                  ? `${(data.latest_run.accuracy * 100).toFixed(2)}%`
                  : "-"}
              </div>
            </div>
          </section>

          {/* Asymmetric Charts Row 1 */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-5 bg-white border border-[#dce1e8] rounded-lg p-5">
              <h2 className="text-sm font-bold text-[#0f172a] mb-4">
                Distribusi Sentimen (Prediksi SVM)
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={sentimentSeries}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={56}
                      outerRadius={90}
                      paddingAngle={2}
                    >
                      {sentimentSeries.map((_, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={SENTIMENT_COLORS[index % SENTIMENT_COLORS.length]}
                        />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex flex-wrap justify-center gap-4 mt-2 text-xs text-[#334155]">
                {sentimentSeries.map((s, i) => (
                  <span key={s.name} className="inline-flex items-center gap-1.5">
                    <span
                      className="w-2.5 h-2.5 rounded-sm"
                      style={{ backgroundColor: SENTIMENT_COLORS[i] }}
                    />
                    {s.name}: <strong className="font-mono-num">{s.value}</strong>
                  </span>
                ))}
              </div>
            </div>

            <div className="lg:col-span-7 bg-white border border-[#dce1e8] rounded-lg p-5">
              <h2 className="text-sm font-bold text-[#0f172a] mb-4">
                Tren Jumlah Ulasan per Periode
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trendSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="periode" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="jumlah"
                      stroke="#1d4ed8"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>

          {/* Charts Row 2 */}
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-6 bg-white border border-[#dce1e8] rounded-lg p-5">
              <h2 className="text-sm font-bold text-[#0f172a] mb-4">
                Distribusi Rating Bintang (1 sampai 5)
              </h2>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={starsSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="jumlah" fill="#12285a" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-6 bg-white border border-[#dce1e8] rounded-lg p-5">
              <h2 className="text-sm font-bold text-[#0f172a] mb-4">
                5 Kata dengan Bobot TF-IDF Tertinggi
              </h2>
              {data.top_terms && data.top_terms.length > 0 ? (
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.top_terms} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="kata" width={90} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="bobot" fill="#1d4ed8" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="text-sm text-[#526071] py-12 text-center">
                  Belum ada bobot kata TF-IDF pada filter ini.
                </p>
              )}
            </div>
          </section>

          {/* Word Cloud */}
          {(data.wordcloud?.positif || data.wordcloud?.negatif) && (
            <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {data.wordcloud?.positif && (
                <div className="bg-white border border-[#dce1e8] rounded-lg py-4 px-[15px]">
                  <h2 className="text-sm font-bold text-[#0f172a] mb-3">
                    Word Cloud Sentimen Positif
                  </h2>
                  <img
                    src={data.wordcloud.positif}
                    alt="Word cloud kata dominan pada ulasan bersentimen positif"
                    width={640}
                    height={320}
                    className="w-full h-auto rounded border border-[#dce1e8]"
                  />
                </div>
              )}
              {data.wordcloud?.negatif && (
                <div className="bg-white border border-[#dce1e8] rounded-lg py-4 px-[15px]">
                  <h2 className="text-sm font-bold text-[#0f172a] mb-3">
                    Word Cloud Sentimen Negatif
                  </h2>
                  <img
                    src={data.wordcloud.negatif}
                    alt="Word cloud kata dominan pada ulasan bersentimen negatif"
                    width={640}
                    height={320}
                    className="w-full h-auto rounded border border-[#dce1e8]"
                  />
                </div>
              )}
            </section>
          )}

          {/* Review Tables with Tabs */}
          <section className="bg-white border border-[#dce1e8] rounded-lg overflow-hidden">
            <div className="px-5 pt-4 border-b border-[#dce1e8] flex flex-wrap items-center justify-between gap-3">
              <div role="tablist" aria-label="Kategori tabel ulasan" className="flex gap-2">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "negatif"}
                  onClick={() => setActiveTab("negatif")}
                  className={`min-h-[40px] px-4 py-2 text-sm font-semibold border-b-2 transition-colors ${
                    activeTab === "negatif"
                      ? "border-[#1d4ed8] text-[#1d4ed8]"
                      : "border-transparent text-[#526071] hover:text-[#0f172a]"
                  }`}
                >
                  Ulasan Negatif Terbaru ({data.table_negatif?.length || 0})
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "terbaru"}
                  onClick={() => setActiveTab("terbaru")}
                  className={`min-h-[40px] px-4 py-2 text-sm font-semibold border-b-2 transition-colors ${
                    activeTab === "terbaru"
                      ? "border-[#1d4ed8] text-[#1d4ed8]"
                      : "border-transparent text-[#526071] hover:text-[#0f172a]"
                  }`}
                >
                  Semua Ulasan Terbaru ({data.table_terbaru?.length || 0})
                </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-[#f9fafb] border-b border-[#dce1e8] text-xs uppercase tracking-wider text-[#526071]">
                    <th className="py-3 px-4">Pengulas</th>
                    <th className="py-3 px-4">Kampus</th>
                    <th className="py-3 px-4">Rating</th>
                    <th className="py-3 px-4">Ulasan</th>
                    <th className="py-3 px-4">Prediksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#eef1f5] text-sm">
                  {activeRows.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-8 px-4 text-center text-[#526071]">
                        Tidak ada ulasan pada kategori filter ini.
                      </td>
                    </tr>
                  ) : (
                    activeRows.map((r) => (
                      <tr key={r.id} className="hover:bg-[#f9fafb]">
                        <td className="py-3 px-4 font-medium text-[#0f172a] whitespace-nowrap">
                          {r.nama || "Anonim"}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap text-[#475569]">{r.kampus}</td>
                        <td className="py-3 px-4 font-mono-num whitespace-nowrap">{r.rating} / 5</td>
                        <td className="py-3 px-4 text-[#334155] max-w-md">{r.ulasan_asli}</td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          <SentimentBadge value={r.label_prediksi} />
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}
