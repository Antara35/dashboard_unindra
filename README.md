# Sistem Analisis Sentimen Ulasan UNINDRA (Hybrid Next.js + Python Flask)

Aplikasi analisis sentimen ulasan Google Maps Universitas Indraprasta PGRI (UNINDRA) Kampus A dan Kampus B berbasis **TF-IDF + Linear SVM** dengan arsitektur **Hybrid**:

- **Frontend (`frontend/`)**: Next.js 15 (App Router, TypeScript, Tailwind CSS v4, Recharts), siap di-deploy gratis ke **Vercel**.
- **Backend (root `/`)**: Python Flask + `scikit-learn`, `Sastrawi`, `ReportLab`, `matplotlib`, siap di-deploy gratis ke **Render** atau **Hugging Face Spaces**.
- **Database**: MySQL lokal (Laragon) atau Cloud MySQL gratis (TiDB Cloud / Aiven).

---

## Cara Menjalankan di Lokal

### 1. Backend Python Flask
1. Nyalakan MySQL (Laragon) di `localhost:3306` dengan database `sentimen_unindra` (import `projek.sql` atau `sql/schema.sql`).
2. Pastikan dependensi terpasang (`pip install -r requirements.txt`).
3. Jalankan backend:
   ```powershell
   python run.py
   ```
   Backend aktif di `http://127.0.0.1:5000`.

### 2. Frontend Next.js
Buka terminal kedua di folder `frontend/`:
```powershell
cd frontend
npm install
npm run dev
```
Frontend aktif di `http://localhost:3000` (request `/api/*` otomatis di-proxy ke `BACKEND_URL` di `frontend/.env.local`).

---

## Cara Upload ke GitHub

### Opsi A: Menggunakan Git (Laragon)
```powershell
$env:PATH += ";C:\laragon\bin\git\bin"
git init
git add .
git commit -m "feat: convert to Hybrid Next.js + Python Flask architecture"
git branch -M main
git remote add origin https://github.com/<username-github-kamu>/<nama-repo>.git
git push -u origin main
```

### Opsi B: Menggunakan GitHub CLI (`gh`)
1. Install GitHub CLI dari https://cli.github.com/
2. Login dan buat repository langsung dari terminal:
   ```powershell
   gh auth login
   gh repo create sentimen-unindra-hybrid --public --source=. --remote=origin --push
   ```

---

## Cara Deploy Gratis

### 1. Database Cloud MySQL (TiDB Cloud / Aiven)
Buat cluster MySQL gratis, import `projek.sql` (atau `sql/schema.sql`), lalu salin connection string-nya sebagai `DATABASE_URL`.

### 2. Backend Python di Render (Gratis)
1. Buka https://render.com lalu pilih **New > Blueprint** (atau **Web Service**) dan sambungkan repo GitHub ini.
2. Render akan otomatis membaca `render.yaml` / `Procfile`.
3. Isi Environment Variables:
   - `DATABASE_URL`: connection string MySQL cloud kamu
   - `FRONTEND_ORIGINS`: URL Vercel kamu (misal `https://sentimen-unindra.vercel.app`)
   - `SECRET_KEY`: string acak yang kuat
4. Setelah aktif, salin URL backend Render (misal `https://sentimen-unindra-api.onrender.com`).

### 3. Frontend Next.js di Vercel (Gratis)
1. Buka https://vercel.com lalu pilih **Add New Project** dan import repo GitHub ini.
2. Pada **Root Directory**, ubah menjadi `frontend`.
3. Tambahkan Environment Variable:
   - `BACKEND_URL`: URL backend Render kamu (misal `https://sentimen-unindra-api.onrender.com`)
4. Klik **Deploy**.
