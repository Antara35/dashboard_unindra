"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();

  const [nama, setNama] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!nama.trim() || !username.trim() || !password) {
      setError("Seluruh kolom wajib diisi.");
      return;
    }
    if (password.length < 8) {
      setError("Kata sandi minimal terdiri dari 8 karakter.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Konfirmasi kata sandi tidak cocok.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiFetch<{ message: string }>("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          nama: nama.trim(),
          username: username.trim(),
          password,
          confirm_password: confirmPassword,
        }),
      });
      setSuccess(res.message);
      setTimeout(() => router.push("/login"), 1200);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registrasi gagal.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-[#f5f6f8] p-6">
      <div className="w-full max-w-md bg-white border border-[#dce1e8] rounded-lg p-7 sm:p-8">
        <div className="flex items-center gap-3 mb-6 pb-5 border-b border-[#dce1e8]">
          <img
            src="/unindra-logo.png"
            alt="Logo Universitas Indraprasta PGRI (UNINDRA)"
            width={40}
            height={40}
            className="w-10 h-10 object-contain"
          />
          <div>
            <h1 className="text-lg font-bold text-[#12285a] leading-tight">
              Buat Akun Pengguna
            </h1>
            <p className="text-xs text-[#526071]">
              Sistem Analisis Sentimen UNINDRA
            </p>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-4 p-3.5 rounded-md border border-red-200 bg-red-50 text-sm text-red-900"
          >
            {error}
          </div>
        )}

        {success && (
          <div
            role="status"
            className="mb-4 p-3.5 rounded-md border border-emerald-200 bg-emerald-50 text-sm text-emerald-900"
          >
            {success}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label
              htmlFor="reg-nama"
              className="block text-sm font-semibold text-[#0f172a] mb-1.5"
            >
              Nama Lengkap
            </label>
            <input
              id="reg-nama"
              type="text"
              required
              value={nama}
              onChange={(e) => setNama(e.target.value)}
              placeholder="Contoh: Budi Santoso"
              className="w-full min-h-[44px] px-3.5 py-2 text-sm rounded-md border border-[#dce1e8] bg-white text-[#0f172a]"
            />
          </div>

          <div>
            <label
              htmlFor="reg-username"
              className="block text-sm font-semibold text-[#0f172a] mb-1.5"
            >
              Username
            </label>
            <input
              id="reg-username"
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Pilih username unik"
              className="w-full min-h-[44px] px-3.5 py-2 text-sm rounded-md border border-[#dce1e8] bg-white text-[#0f172a]"
            />
          </div>

          <div>
            <label
              htmlFor="reg-password"
              className="block text-sm font-semibold text-[#0f172a] mb-1.5"
            >
              Kata Sandi (minimal 8 karakter)
            </label>
            <input
              id="reg-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimal 8 karakter"
              className="w-full min-h-[44px] px-3.5 py-2 text-sm rounded-md border border-[#dce1e8] bg-white text-[#0f172a]"
            />
          </div>

          <div>
            <label
              htmlFor="reg-confirm"
              className="block text-sm font-semibold text-[#0f172a] mb-1.5"
            >
              Konfirmasi Kata Sandi
            </label>
            <input
              id="reg-confirm"
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Ulangi kata sandi"
              className="w-full min-h-[44px] px-3.5 py-2 text-sm rounded-md border border-[#dce1e8] bg-white text-[#0f172a]"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[44px] px-4 py-2.5 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af] active:bg-[#12285a] disabled:opacity-60 transition-colors"
          >
            {submitting ? "Mendaftarkan..." : "Daftar Sekarang"}
          </button>
        </form>

        <p className="mt-6 text-sm text-center text-[#475569]">
          Sudah memiliki akun?{" "}
          <Link href="/login" className="font-semibold text-[#1d4ed8] hover:underline">
            Masuk di sini
          </Link>
        </p>
      </div>
    </main>
  );
}
