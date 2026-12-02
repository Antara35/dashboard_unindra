export interface UserInfo {
  id: number;
  username: string;
  nama: string;
  role: "admin" | "user" | string;
  is_admin: boolean;
}

export interface KlasifikasiRun {
  id: number;
  waktu: string | null;
  rasio_train: number;
  seed: number;
  parameter_tfidf: string | null;
  model_file: string | null;
  waktu_latih: number | null;
  accuracy: number | null;
  macro_precision: number | null;
  macro_recall: number | null;
  macro_f1: number | null;
  cv_accuracy: number | null;
  confusion_matrix: number[][] | null;
  status: "data_siap" | "model_terlatih" | "selesai" | string;
}

export interface PaginationInfo {
  page: number;
  per_page: number;
  total: number;
  pages: number;
  has_prev: boolean;
  has_next: boolean;
}

export interface ReviewItem {
  id: number;
  nama: string | null;
  kampus: string;
  rating: number;
  tanggal: string | null;
  ulasan_asli: string;
  ulasan_bersih: string | null;
  label: string | null;
  label_prediksi: string | null;
}

export interface TaskStatus {
  id?: string;
  status: "pending" | "running" | "completed" | "error" | "not_found";
  current?: number;
  total?: number;
  percent: number;
  message: string;
  result?: Record<string, unknown> | null;
  error?: string | null;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  headers.set("Accept", "application/json");

  const res = await fetch(path, {
    ...options,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await res.json()
    : null;

  if (!res.ok) {
    const msg =
      (data && (data.message || data.error)) ||
      `Permintaan gagal dengan kode ${res.status}.`;
    throw new ApiError(msg, res.status);
  }

  return data as T;
}
