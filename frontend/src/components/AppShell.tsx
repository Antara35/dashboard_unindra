"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthContext";
import { apiFetch } from "@/lib/api";
import {
  IconChevron,
  IconClose,
  IconDashboard,
  IconLogout,
  IconMenu,
  IconPipeline,
  IconReport,
  IconReviews,
} from "@/components/Icons";
import { LoadingPanel } from "@/components/StatePanels";

interface AppShellProps {
  children: React.ReactNode;
  adminOnly?: boolean;
}

export function AppShell({ children, adminOnly = false }: AppShellProps) {
  const { user, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [mlOpen, setMlOpen] = useState(pathname.startsWith("/klasifikasi"));
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (pathname.startsWith("/klasifikasi")) {
      setMlOpen(true);
    }
    setMobileOpen(false);
  }, [pathname]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  useEffect(() => {
    let active = true;
    apiFetch<{ status: string }>("/api/health")
      .then((res) => {
        if (active) setApiOnline(res.status === "ok");
      })
      .catch(() => {
        if (active) setApiOnline(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleLogout = async () => {
    await logout();
    router.replace("/login");
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <LoadingPanel message="Memeriksa sesi pengguna..." />
        </div>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);

  const sidebarContent = (
    <div className="flex flex-col h-full bg-white border-r border-[#dce1e8]">
      <div className="flex items-center justify-between px-5 py-4 border-b border-[#dce1e8]">
        <Link href="/" className="flex items-center gap-3 no-underline">
          <img
            src="/unindra-logo.png"
            alt="Logo Universitas Indraprasta PGRI (UNINDRA)"
            width={36}
            height={36}
            className="w-9 h-9 object-contain shrink-0"
          />
          <div>
            <div className="text-sm font-extrabold tracking-tight text-[#12285a] leading-tight">
              UNINDRA
            </div>
            <div className="text-xs font-medium text-[#526071] leading-tight">
              Analisis Sentimen
            </div>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          aria-label="Tutup menu navigasi"
          className="lg:hidden min-h-[44px] min-w-[44px] inline-flex items-center justify-center rounded-md text-[#475569] hover:bg-slate-100"
        >
          <IconClose />
        </button>
      </div>

      <nav aria-label="Navigasi utama" className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        <div>
          <div className="px-3 mb-2 text-[11px] font-bold tracking-wider uppercase text-[#526071]">
            Menu Utama
          </div>
          <ul className="space-y-1 list-none m-0 p-0">
            <li>
              <Link
                href="/"
                className={`flex items-center gap-3 min-h-[44px] px-3 py-2 text-sm rounded-md transition-colors ${
                  isActive("/")
                    ? "bg-[#eef4ff] text-[#1d4ed8] font-semibold"
                    : "text-[#334155] hover:bg-slate-100 font-medium"
                }`}
              >
                <IconDashboard />
                <span>Dashboard</span>
              </Link>
            </li>

            {user.is_admin && (
              <li>
                <Link
                  href="/reviews"
                  className={`flex items-center gap-3 min-h-[44px] px-3 py-2 text-sm rounded-md transition-colors ${
                    isActive("/reviews")
                      ? "bg-[#eef4ff] text-[#1d4ed8] font-semibold"
                      : "text-[#334155] hover:bg-slate-100 font-medium"
                  }`}
                >
                  <IconReviews />
                  <span>Data Ulasan</span>
                </Link>
              </li>
            )}
          </ul>
        </div>

        {user.is_admin && (
          <div>
            <div className="px-3 mb-2 text-[11px] font-bold tracking-wider uppercase text-[#526071]">
              Machine Learning
            </div>
            <button
              type="button"
              onClick={() => setMlOpen((v) => !v)}
              aria-expanded={mlOpen}
              className={`w-full flex items-center justify-between min-h-[44px] px-3 py-2 text-sm rounded-md transition-colors ${
                pathname.startsWith("/klasifikasi")
                  ? "bg-[#eef4ff] text-[#1d4ed8] font-semibold"
                  : "text-[#334155] hover:bg-slate-100 font-medium"
              }`}
            >
              <span className="flex items-center gap-3">
                <IconPipeline />
                <span>Klasifikasi SVM</span>
              </span>
              <IconChevron
                className={`w-4 h-4 transition-transform ${mlOpen ? "rotate-180" : ""}`}
              />
            </button>

            {mlOpen && (
              <ul className="mt-1 ml-4 pl-3 border-l border-[#dce1e8] space-y-1 list-none p-0">
                {[
                  { href: "/klasifikasi/training", label: "Data Training" },
                  { href: "/klasifikasi/testing", label: "Data Testing" },
                  { href: "/klasifikasi/proses", label: "Proses Klasifikasi" },
                  { href: "/klasifikasi/hasil", label: "Hasil Klasifikasi" },
                ].map((item) => (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      className={`flex items-center min-h-[40px] px-3 py-1.5 text-sm rounded-md transition-colors ${
                        isActive(item.href)
                          ? "bg-[#eef4ff] text-[#1d4ed8] font-semibold"
                          : "text-[#475569] hover:bg-slate-100 hover:text-[#0f172a]"
                      }`}
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {user.is_admin && (
          <div>
            <div className="px-3 mb-2 text-[11px] font-bold tracking-wider uppercase text-[#526071]">
              Dokumen
            </div>
            <ul className="space-y-1 list-none m-0 p-0">
              <li>
                <Link
                  href="/laporan"
                  className={`flex items-center gap-3 min-h-[44px] px-3 py-2 text-sm rounded-md transition-colors ${
                    isActive("/laporan")
                      ? "bg-[#eef4ff] text-[#1d4ed8] font-semibold"
                      : "text-[#334155] hover:bg-slate-100 font-medium"
                  }`}
                >
                  <IconReport />
                  <span>Laporan PDF</span>
                </Link>
              </li>
            </ul>
          </div>
        )}
      </nav>

      <div className="px-4 py-3 border-t border-[#dce1e8] bg-[#f9fafb] text-xs text-[#475569]">
        <div className="flex items-center gap-2">
          <span
            className={`w-2 h-2 rounded-full shrink-0 ${
              apiOnline === true
                ? "bg-emerald-600"
                : apiOnline === false
                ? "bg-red-600"
                : "bg-amber-500"
            }`}
            aria-hidden="true"
          />
          <span>
            API Python:{" "}
            {apiOnline === true
              ? "Terhubung"
              : apiOnline === false
              ? "Tidak terhubung"
              : "Memeriksa..."}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#f5f6f8]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/45"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-72 max-w-[85vw] h-full">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-16 bg-white border-b border-[#dce1e8] px-4 lg:px-7 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Buka menu navigasi"
              className="lg:hidden min-h-[44px] min-w-[44px] inline-flex items-center justify-center rounded-md border border-[#dce1e8] text-[#334155] hover:bg-slate-100"
            >
              <IconMenu />
            </button>
            <div className="text-xs font-medium text-[#526071] hidden sm:block">
              Universitas Indraprasta PGRI (UNINDRA)
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2.5 pr-2">
              <div
                aria-hidden="true"
                className="w-8 h-8 rounded-full bg-[#12285a] text-white text-xs font-bold flex items-center justify-center shrink-0"
              >
                {(user.nama || user.username).slice(0, 1).toUpperCase()}
              </div>
              <div className="hidden sm:block text-right">
                <div className="text-sm font-semibold text-[#0f172a] leading-tight">
                  {user.nama}
                </div>
                <div className="text-[11px] font-mono-num uppercase text-[#526071] leading-tight">
                  {user.role}
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 min-h-[40px] px-3 py-1.5 text-xs font-semibold rounded-md border border-[#dce1e8] text-[#334155] bg-white hover:bg-red-50 hover:text-red-800 hover:border-red-200 transition-colors"
            >
              <IconLogout />
              <span>Keluar</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-7 max-w-[1400px] w-full mx-auto">
          {adminOnly && !user.is_admin ? (
            <div className="bg-white border border-[#dce1e8] rounded-lg p-8 text-center max-w-lg mx-auto mt-8">
              <h1 className="text-lg font-bold text-[#12285a] mb-2">
                Akses Khusus Administrator
              </h1>
              <p className="text-sm text-[#475569] mb-5">
                Halaman ini hanya dapat diakses oleh akun dengan peran Administrator.
              </p>
              <Link
                href="/"
                className="inline-flex items-center justify-center min-h-[44px] px-5 py-2 text-sm font-semibold rounded-md bg-[#1d4ed8] text-white hover:bg-[#1e40af]"
              >
                Kembali ke Dashboard
              </Link>
            </div>
          ) : (
            children
          )}
        </main>

        <footer className="px-6 py-4 border-t border-[#dce1e8] bg-white text-xs text-[#526071] flex flex-wrap items-center justify-between gap-2">
          <span>Sistem Analisis Sentimen Ulasan Google Maps UNINDRA</span>
          <span className="font-mono-num">TF-IDF + Linear SVM (Hybrid Next.js &amp; Flask)</span>
        </footer>
      </div>
    </div>
  );
}
