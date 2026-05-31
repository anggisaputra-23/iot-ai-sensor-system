# Laporan Analisis: Integrasi IoT, Web, dan AI

## Pendahuluan
Laporan ini menjelaskan secara ringkas bagaimana tiga platform — IoT (sensor & simulasi), Web (PHP + MySQL), dan AI (Python + scikit-learn) — saling terintegrasi dalam proyek `iot-ai-sensor-system-main`.

## Gambaran Arsitektur
- IoT: perangkat fisik atau simulasi yang menghasilkan data sensor (temperature, humidity, CO, LPG, smoke, light_intensity, motion_status).
- Web: aplikasi PHP menyediakan dashboard dan API untuk menerima, menyimpan, dan men-trigger proses prediksi.
- AI: model scikit-learn yang disimpan sebagai file `.pkl` dan dieksekusi oleh script Python `ai_model/predict.py` untuk menghasilkan label dan skor prediksi.

Komponen utama dan letak file:
- `simulation/generate_sensor.php` — membuat data simulasi dan menyimpan ke DB.
- `api/generate_and_predict.php`, `api/predict_sensor.php` — endpoint yang memanggil Python untuk prediksi.
- `config/database.php` — konfigurasi MySQL.
- `ai_model/*` — model (`model.pkl`, `scaler.pkl`, `label_encoder.pkl`), `predict.py`, dan `requirements.txt`.

## Alur Data (step-by-step)
1. Generate: Web (simulasi) atau perangkat IoT mengirim data sensor ke API atau langsung ke DB.
2. Simpan: API menulis record baru ke tabel `sensor_data` di MySQL.
3. Prediksi: PHP memanggil `ai_model/predict.py` (melalui `shell_exec`) dengan input JSON berisi fitur sensor.
4. Model: Python memuat scaler & model, melakukan transformasi, memprediksi label dan probabilitas.
5. Hasil: Python mengembalikan JSON; PHP menyimpan `prediction_label`, `prediction_score`, dan `prediction_reason` ke DB.
6. Tampilan: `index.php` membaca record terakhir dan menampilkan pada dashboard (real-time jika diaktifkan).

## Peran dan Tanggung Jawab Platform
- IoT: penyedia data (nyata atau simulasi). Kualitas data mempengaruhi akurasi AI.
- Web: orkestrator — menerima/membuat data, memanggil AI, menyimpan hasil, dan menyajikan UI.
- AI: keputusan otomatis (prediksi) berdasarkan model; menjadi ‘brain’ untuk memberi label NORMAL/WARNING/DANGER.

## Keterkaitan Teknis & Tantangan
- Interproses: PHP memanggil Python sebagai proses eksternal. Hal ini sederhana namun bergantung pada path Python/permission.
- Dependency & versi: model `.pkl` sensitif terhadap versi scikit-learn; mismatch dapat menimbulkan peringatan atau kesalahan saat unpickle.
- Skalabilitas: memanggil Python via `shell_exec` untuk setiap request memiliki overhead; untuk beban tinggi, pertimbangkan service microservice (Flask/FastAPI) atau model server (TorchServe, Triton) agar persistent.
- Keamanan: sanitasi input, pembatasan akses API, dan permission eksekusi harus dikontrol (agar PHP/Apache tidak dieksploitasi untuk eksekusi arbitrary).

## Rekomendasi Praktis
- Pastikan environment reproducible: catat `requirements.txt` dan gunakan versi scikit-learn yang sama saat training dan inference.
- Untuk deployment nyata: bungkus Python ke service HTTP (FastAPI) agar uptime dan latency lebih baik.
- Tambah logging dan error handling pada API (simpan raw output Python saat error untuk debugging).
- Jika data nyata digunakan, tambahkan validasi, normalisasi, dan monitoring drift model.

## Kesimpulan
Integrasi IoT, Web, dan AI di proyek ini sudah mengikuti pola klasik: sensor → penyimpanan → inference → penyajian. Implementasi sekarang cocok untuk demo/pendidikan dan prototyping; untuk produksi perlu perbaikan pada versi dependency, arsitektur inference, dan keamanan.

---
Laporan dibuat otomatis oleh developer tools untuk kebutuhan dokumentasi tugas/praktikum.
