"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/components/AuthContext";

export default function LoginPage() {
  const { user, refreshUser } = useAuth();
  const router = useRouter();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      router.replace("/");
    }
  }, [user, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!username.trim() || !password) {
      setError("Username dan kata sandi wajib diisi.");
      return;
    }

    setSubmitting(true);
    try {
      await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ username: username.trim(), password }),
      });
      await refreshUser();
      router.replace("/");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Gagal masuk ke sistem. Periksa kredensial Anda."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen grid lg:grid-cols-12 bg-[#f5f6f8]">
      <section className="lg:col-span-5 bg-[#12285a] text-white p-8 lg:p-12 flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-3 mb-10">
            <img
              src="/unindra-logo.png"
              alt="Logo Universitas Indraprasta PGRI (UNINDRA)"
              width={48}
              height={48}
              fetchPriority="high"
              className="w-12 h-12 object-contain bg-white rounded-md p-1"
            />
            <div>
              <div className="text-sm font-bold tracking-tight">UNINDRA</div>
              <div className="text-xs text-blue-200">Universitas Indraprasta PGRI</div>
            </div>
          </div>

          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight leading-snug mb-4">
            Sistem Analisis Sentimen Ulasan Kampus
          </h1>
          <p className="text-sm text-blue-100 leading-relaxed max-w-md">
            Platform evaluasi ulasan Google Maps Kampus A dan Kampus B menggunakan ekstraksi fitur TF-IDF dan algoritma Support Vector Machine (Linear SVM).
          </p>
        </div>

        <div className="mt-10 pt-6 border-t border-white/15 text-xs text-blue-200 font-mono-num">
          Arsitektur Hybrid: Next.js + Python Flask ML
        </div>
      </section>

      <section className="lg:col-span-7 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md bg-white border border-[#dce1e8] rounded-lg p-7 sm:p-8">
          <div className="mb-6">
            <h2 className="text-xl font-bold text-[#0f172a] mb-1">Masuk ke Sistem</h2>
            <p className="text-sm text-[#475569]">
              Gunakan akun administrator atau pengguna terdaftar untuk melanjutkan.
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="mb-5 p-3.5 rounded-md border border-red-200 bg-red-50 text-sm text-red-900"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <div>
              <label
                htmlFor="login-username"
                className="block text-sm font-semibold text-[#0f172a] mb-1.5"
              >
                Username
              </label>
              <input
                id="login-username"
                name="username"
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Masukkan username"
                className="w-full min-h-[44px] px-3.5 py-2 text-sm rounded-md border border-[#dce1e8] bg-white text-[#0f172a] focus:border-[#1d4ed8]"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-sm font-semibold text-[#0f172a] mb-1.5"
              >
                Kata Sandi
              </label>
              <input
                id="login-password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Masukkan kata sandi"
                className="w-full min-h-[44px] px-3.5 py-2 text-sm rounded-md border border-[#dce1e8] bg-white text-[#0f172a] focus:border-[#1d4ed8]"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full min-h-[44px] px-4 py-2.5 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af] active:bg-[#12285a] disabled:opacity-60 transition-colors"
            >
              {submitting ? "Memverifikasi..." : "Masuk ke Dashboard"}
            </button>
          </form>

          <p className="mt-6 text-sm text-center text-[#475569]">
            Belum punya akun?{" "}
            <Link
              href="/register"
              className="font-semibold text-[#1d4ed8] hover:underline"
            >
              Daftar Akun Baru
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}
