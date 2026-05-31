# IoT Environmental Sensor Monitoring — Windows / Laragon Friendly

Project ini adalah versi ringkas dan disesuaikan untuk lingkungan Windows (Laragon/XAMPP). Aplikasi menggunakan PHP + MySQL untuk frontend/API dan Python lokal (`ai_model/predict.py`) untuk memuat model `.pkl` dan mengembalikan prediksi JSON.

Ringkasan singkat:
- PHP (native) sebagai dashboard dan API
- MySQL untuk penyimpanan data (`sensor_data`)
- Python (virtualenv) untuk memuat model scikit-learn

Lokasi proyek yang saya pakai untuk contoh: `D:/laragon/www/iot-ai-sensor-system-main`.

Persyaratan
- Windows (10/11) dengan Laragon atau XAMPP (Apache + MySQL)
- Python 3.10–3.13 (teruji di 3.14 pada lingkungan ini)
- Git (opsional)

Langkah menjalankan (cepat)

1) Jalankan layanan web dan database

- Buka Laragon/XAMPP dan pastikan Apache + MySQL berjalan.

2) Tempatkan proyek di folder web server

- Untuk Laragon contoh: `D:/laragon/www/iot-ai-sensor-system-main` (sudah pada lokasi ini).

3) Import database

Gunakan phpMyAdmin atau PowerShell (direkomendasikan di Windows):

```powershell
Get-Content .\database.sql -Raw | mysql -u root
```

Tambahkan `-p` jika MySQL Anda menggunakan password, misal `mysql -u root -p`.

4) Siapkan Python virtual environment dan install dependencies

```powershell
cd D:/laragon/www/iot-ai-sensor-system-main
python -m venv venv
.\venv\Scripts\Activate.ps1    # PowerShell
pip install -r ai_model\requirements.txt
```

5) Pastikan file model ada

- Letakkan `model.pkl`, `scaler.pkl`, dan `label_encoder.pkl` di folder `ai_model/`.

6) Tes script Python secara manual

```powershell
.\venv\Scripts\python.exe ai_model\predict.py '{"temperature":36.5,"humidity":70,"co":0.005,"lpg":0.008,"smoke":0.45,"light_intensity":700,"motion_status":1}'
```

Contoh output:

```json
{"status":"success","prediction_label":"WARNING","prediction_score":0.62,"prediction_code":2}
```

7) Akses dashboard web

- Buka: `http://localhost/iot-ai-sensor-system-main/`
- Tombol utama:
  - `Generate Data Sensor` → membuat satu record simulasi.
  - `Prediksi dengan AI` → memanggil `api/predict_sensor.php` untuk record terakhir.
  - `Generate + Prediksi Sekarang` → memanggil `api/generate_and_predict.php` (sudah saya uji end-to-end).
  - `Start Realtime 30 Detik` → otomatis generate + predict setiap 30 detik.

Integrasi PHP ↔ Python
- Saya memperbarui API agar mendeteksi Python di Windows (`venv\Scripts\python.exe`) atau di Linux (`venv/bin/python`) serta fallback ke `python` di PATH. Jadi PHP akan memanggil interpreter yang benar pada Windows.

Tes endpoint (PowerShell):

```powershell
Invoke-RestMethod 'http://localhost/iot-ai-sensor-system-main/api/generate_and_predict.php'
Invoke-RestMethod 'http://localhost/iot-ai-sensor-system-main/api/predict_sensor.php'
```

Catatan penting dan troubleshooting
- Jika PHP tidak bisa memanggil Python, periksa bahwa `venv\Scripts\python.exe` ada dan user Apache/IIS memiliki permission untuk mengeksekusi file tersebut.
- Anda mungkin melihat peringatan versi scikit-learn saat memuat `.pkl` (mis. model dibuat dengan 1.6.1 dan lingkungan 1.8.0). Biasanya masih bekerja, tapi untuk hasil yang aman gunakan versi yang sama:

```powershell
.\venv\Scripts\python.exe -m pip install scikit-learn==1.6.1
```

- Jika ingin melihat raw output Python dari PHP, cek `error_log` Apache atau tambahkan logging sementara pada API sebelum JSON decode.

File-file penting
- `index.php` — dashboard utama
- `config/database.php` — konfigurasi koneksi database
- `ai_model/predict.py` — script prediksi Python
- `ai_model/requirements.txt` — dependensi Python
- `api/generate_and_predict.php` — generate + panggil model (tested)
- `api/predict_sensor.php` — prediksi record terakhir

Jika Anda mau, saya bisa:
- Membuat file `RUNNING.md`/dokumentasi singkat di repo (saya bisa langsung menambahkan), atau
- Commit perubahan README ke repo dan buat branch, atau
- Jalankan beberapa tes end-to-end lagi dan kirim hasil.

--
README diperbarui untuk cocok dengan lingkungan Windows/Laragon.

$co = (float) $co;
$lpg = (float) $lpg;
$smoke = (float) $smoke;
$light_intensity = (int) $light_intensity;
$motion_status = (int) $motion_status;

$stmt = $conn->prepare("
    INSERT INTO sensor_data 
    (
        device_id,
        temperature,
        humidity,
        co,
        lpg,
        smoke,
        light_intensity,
        motion_status
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
");

$stmt->bind_param(
    "sdddddii",
    $device_id,
    $temperature,
    $humidity,
    $co,
    $lpg,
    $smoke,
    $light_intensity,
    $motion_status
);

if ($stmt->execute()) {
    echo json_encode([
        "status" => "success",
        "message" => "Data sensor berhasil disimpan",
        "insert_id" => $stmt->insert_id
    ]);
} else {
    http_response_code(500);
    echo json_encode([
        "status" => "error",
        "message" => "Gagal menyimpan data sensor",
        "error" => $stmt->error
    ]);
}

$stmt->close();
$conn->close();

?>
```

## 12. API Prediksi dengan Model Python

Buat file:

```text
api/predict_sensor.php
```

Isi file:

```php
<?php

header("Content-Type: application/json");
require_once "../config/database.php";

$sql = "SELECT * FROM sensor_data ORDER BY id DESC LIMIT 1";
$result = $conn->query($sql);

if (!$result || $result->num_rows == 0) {
    echo json_encode([
        "status" => "error",
        "message" => "Belum ada data sensor"
    ]);
    exit;
}

$sensor = $result->fetch_assoc();

$inputData = [
    "temperature" => (float) $sensor["temperature"],
    "humidity" => (float) $sensor["humidity"],
    "co" => (float) $sensor["co"],
    "lpg" => (float) $sensor["lpg"],
    "smoke" => (float) $sensor["smoke"],
    "light_intensity" => (float) $sensor["light_intensity"],
    "motion_status" => (int) $sensor["motion_status"]
];

$jsonInput = json_encode($inputData);

$projectRoot = realpath(__DIR__ . "/..");

$pythonPath = $projectRoot . "/venv/bin/python";
$scriptPath = $projectRoot . "/ai_model/predict.py";

if (!file_exists($pythonPath)) {
    echo json_encode([
        "status" => "error",
        "message" => "Python virtual environment tidak ditemukan di: " . $pythonPath
    ]);
    exit;
}

if (!file_exists($scriptPath)) {
    echo json_encode([
        "status" => "error",
        "message" => "File predict.py tidak ditemukan di: " . $scriptPath
    ]);
    exit;
}

$command = escapeshellcmd($pythonPath) . " " .
           escapeshellarg($scriptPath) . " " .
           escapeshellarg($jsonInput);

$output = shell_exec($command);

if ($output === null || trim($output) === "") {
    echo json_encode([
        "status" => "error",
        "message" => "Python script tidak menghasilkan output."
    ]);
    exit;
}

$prediction = json_decode($output, true);

if (!$prediction) {
    echo json_encode([
        "status" => "error",
        "message" => "Output Python tidak valid.",
        "raw_output" => $output
    ]);
    exit;
}

if ($prediction["status"] !== "success") {
    echo json_encode($prediction);
    exit;
}

$predictionLabel = $prediction["prediction_label"];
$predictionScore = (float) $prediction["prediction_score"];
$sensorId = (int) $sensor["id"];

$predictionReason = "Model AI memprediksi status " . $predictionLabel .
    " berdasarkan fitur temperature, humidity, CO, LPG, smoke, light intensity, dan motion status.";

$stmt = $conn->prepare("
    UPDATE sensor_data
    SET prediction_label = ?, prediction_score = ?, prediction_reason = ?
    WHERE id = ?
");

$stmt->bind_param("sdsi", $predictionLabel, $predictionScore, $predictionReason, $sensorId);

if ($stmt->execute()) {
    echo json_encode([
        "status" => "success",
        "message" => "Prediksi berhasil diproses menggunakan model AI.",
        "prediction_label" => $predictionLabel,
        "prediction_score" => $predictionScore,
        "prediction_reason" => $predictionReason
    ]);
} else {
    echo json_encode([
        "status" => "error",
        "message" => "Gagal menyimpan hasil prediksi ke database.",
        "error" => $stmt->error
    ]);
}

$stmt->close();
$conn->close();

?>
```

## 13. API Generate dan Prediksi Realtime

Buat file:

```text
api/generate_and_predict.php
```

Isi file:

```php
<?php

header("Content-Type: application/json");
require_once "../config/database.php";

$device_id = "IOT-DEVICE-001";

$temperature = rand(250, 420) / 10;
$humidity = rand(300, 900) / 10;
$co = rand(100, 900) / 100000;
$lpg = rand(100, 1200) / 100000;
$smoke = rand(100, 900) / 1000;
$light_intensity = rand(0, 1000);
$motion_status = rand(0, 1);

$stmt = $conn->prepare("
    INSERT INTO sensor_data
    (
        device_id,
        temperature,
        humidity,
        co,
        lpg,
        smoke,
        light_intensity,
        motion_status
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
");

$stmt->bind_param(
    "sdddddii",
    $device_id,
    $temperature,
    $humidity,
    $co,
    $lpg,
    $smoke,
    $light_intensity,
    $motion_status
);

if (!$stmt->execute()) {
    echo json_encode([
        "status" => "error",
        "message" => "Gagal menyimpan data sensor",
        "error" => $stmt->error
    ]);
    exit;
}

$sensor_id = $stmt->insert_id;
$stmt->close();

$inputData = [
    "temperature" => (float) $temperature,
    "humidity" => (float) $humidity,
    "co" => (float) $co,
    "lpg" => (float) $lpg,
    "smoke" => (float) $smoke,
    "light_intensity" => (float) $light_intensity,
    "motion_status" => (int) $motion_status
];

$jsonInput = json_encode($inputData);

$projectRoot = realpath(__DIR__ . "/..");

$pythonPath = $projectRoot . "/venv/bin/python";
$scriptPath = $projectRoot . "/ai_model/predict.py";

$command = escapeshellcmd($pythonPath) . " " .
           escapeshellarg($scriptPath) . " " .
           escapeshellarg($jsonInput);

$output = shell_exec($command);

if ($output === null || trim($output) === "") {
    echo json_encode([
        "status" => "error",
        "message" => "Python script tidak menghasilkan output"
    ]);
    exit;
}

$prediction = json_decode($output, true);

if (!$prediction || $prediction["status"] !== "success") {
    echo json_encode([
        "status" => "error",
        "message" => "Prediksi gagal",
        "raw_output" => $output
    ]);
    exit;
}

$prediction_label = $prediction["prediction_label"];
$prediction_score = (float) $prediction["prediction_score"];

$prediction_reason = "Model AI memprediksi status " . $prediction_label .
    " berdasarkan fitur temperature, humidity, CO, LPG, smoke, light intensity, dan motion status.";

$updateStmt = $conn->prepare("
    UPDATE sensor_data
    SET prediction_label = ?, prediction_score = ?, prediction_reason = ?
    WHERE id = ?
");

$updateStmt->bind_param(
    "sdsi",
    $prediction_label,
    $prediction_score,
    $prediction_reason,
    $sensor_id
);

if (!$updateStmt->execute()) {
    echo json_encode([
        "status" => "error",
        "message" => "Gagal menyimpan hasil prediksi",
        "error" => $updateStmt->error
    ]);
    exit;
}

$updateStmt->close();

$finalStmt = $conn->prepare("
    SELECT * FROM sensor_data
    WHERE id = ?
    LIMIT 1
");

$finalStmt->bind_param("i", $sensor_id);
$finalStmt->execute();

$result = $finalStmt->get_result();
$finalData = $result->fetch_assoc();

$finalStmt->close();
$conn->close();

echo json_encode([
    "status" => "success",
    "message" => "Data sensor berhasil dibuat dan diprediksi otomatis",
    "data" => $finalData
]);

?>
```

## 14. API Riwayat Data Sensor

Buat file:

```text
api/get_sensor_history.php
```

Isi file:

```php
<?php

header("Content-Type: application/json");
require_once "../config/database.php";

$limit = $_GET["limit"] ?? 20;
$limit = (int) $limit;

if ($limit <= 0 || $limit > 100) {
    $limit = 20;
}

$stmt = $conn->prepare("
    SELECT * FROM sensor_data
    ORDER BY id DESC
    LIMIT ?
");

$stmt->bind_param("i", $limit);
$stmt->execute();

$result = $stmt->get_result();

$data = [];

while ($row = $result->fetch_assoc()) {
    $data[] = $row;
}

echo json_encode([
    "status" => "success",
    "data" => $data
]);

$stmt->close();
$conn->close();

?>
```

## 15. Simulasi Sensor Manual

Buat file:

```text
simulation/generate_sensor.php
```

Isi file:

```php
<?php

header("Content-Type: application/json");

$device_id = "IOT-DEVICE-001";

$temperature = rand(250, 420) / 10;
$humidity = rand(300, 900) / 10;
$co = rand(100, 900) / 100000;
$lpg = rand(100, 1200) / 100000;
$smoke = rand(100, 900) / 1000;
$light_intensity = rand(0, 1000);
$motion_status = rand(0, 1);

$url = "http://localhost/iot-ai-sensor-system/api/insert_sensor.php";

$data = [
    "device_id" => $device_id,
    "temperature" => $temperature,
    "humidity" => $humidity,
    "co" => $co,
    "lpg" => $lpg,
    "smoke" => $smoke,
    "light_intensity" => $light_intensity,
    "motion_status" => $motion_status
];

$options = [
    "http" => [
        "header" => "Content-Type: application/x-www-form-urlencoded\r\n",
        "method" => "POST",
        "content" => http_build_query($data),
        "timeout" => 10
    ]
];

$context = stream_context_create($options);
$response = file_get_contents($url, false, $context);

if ($response === false) {
    http_response_code(500);
    echo json_encode([
        "status" => "error",
        "message" => "Gagal mengirim data sensor ke API"
    ]);
    exit;
}

echo $response;

?>
```

## 16. Dashboard Web

Dashboard utama berada pada file:

```text
index.php
```

Fungsi utama dashboard:

1. Menampilkan data sensor terbaru.
2. Menampilkan riwayat data sensor.
3. Menjalankan generate sensor manual.
4. Menjalankan prediksi manual.
5. Menjalankan generate dan prediksi otomatis.
6. Menjalankan realtime setiap 30 detik.

## 17. Cara Menjalankan Aplikasi

Aktifkan XAMPP:

```text
Apache: Start
MySQL: Start
```

Pastikan database sudah dibuat melalui phpMyAdmin.

Buka aplikasi:

```text
http://localhost/iot-ai-sensor-system/
```

## 18. Urutan Penggunaan

Untuk penggunaan manual:

```text
1. Klik Generate Data Sensor.
2. Klik Prediksi dengan AI.
3. Hasil prediksi muncul di dashboard.
```

Untuk penggunaan otomatis:

```text
1. Klik Start Realtime 30 Detik.
2. Sistem akan generate data sensor baru.
3. Sistem langsung menjalankan prediksi AI.
4. Dashboard diperbarui otomatis.
5. Proses diulang setiap 30 detik.
```

## 19. Troubleshooting

### 19.1 Python virtual environment tidak ditemukan

Pesan error:

```text
Python virtual environment tidak ditemukan
```

Solusi:

Pastikan folder `venv` berada di root project:

```text
iot-ai-sensor-system/venv/
```

Jika belum ada, buat ulang:

```bash
python3 -m venv venv
source venv/bin/activate
pip install pandas numpy scikit-learn joblib
```

### 19.2 File predict.py tidak ditemukan

Pesan error:

```text
File predict.py tidak ditemukan
```

Solusi:

Pastikan file berada di:

```text
ai_model/predict.py
```

### 19.3 File model tidak ditemukan

Pastikan tiga file ini ada di folder `ai_model`:

```text
model.pkl
scaler.pkl
label_encoder.pkl
```

### 19.4 Output Python tidak valid

Pesan error:

```text
Output Python tidak valid
```

Solusi:

Tes script Python secara manual:

```bash
source venv/bin/activate
python ai_model/predict.py '{"temperature":36.5,"humidity":70,"co":0.005,"lpg":0.008,"smoke":0.45,"light_intensity":700,"motion_status":1}'
```

Jika error muncul, perbaiki dependency Python atau cek kompatibilitas versi scikit-learn.

### 19.5 shell_exec tidak berjalan

Jika PHP tidak bisa menjalankan Python, cek apakah `shell_exec()` aktif.

Buat file `check_shell.php`:

```php
<?php
echo shell_exec("whoami");
?>
```

Buka melalui browser:

```text
http://localhost/iot-ai-sensor-system/check_shell.php
```

Jika tidak ada output, kemungkinan `shell_exec()` dinonaktifkan di konfigurasi PHP.

### 19.6 Permission error pada macOS

Jika Python tidak bisa dipanggil, jalankan:

```bash
chmod +x venv/bin/python
chmod +x ai_model/predict.py
```

## 20. Endpoint API

Daftar endpoint:

| Endpoint | Method | Fungsi |
|---|---|---|
| `/api/insert_sensor.php` | POST | Menyimpan data sensor |
| `/api/predict_sensor.php` | GET | Memprediksi data sensor terbaru |
| `/api/get_sensor_history.php` | GET | Mengambil riwayat data sensor |
| `/api/generate_and_predict.php` | GET | Generate data sensor dan prediksi otomatis |
| `/simulation/generate_sensor.php` | GET | Generate data sensor manual |

## 21. Catatan Penting

Project ini menggunakan model AI yang sudah dibuat sebelumnya. Dokumentasi ini tidak membahas proses training model di Google Colab.

Aplikasi ini berfokus pada:

1. Pembuatan web PHP MySQL.
2. Penyimpanan data sensor.
3. Integrasi PHP dengan Python lokal.
4. Pembacaan file model `.pkl`.
5. Prediksi otomatis pada dashboard web.

## 22. Ringkasan Alur Kerja

```text
User membuka dashboard
      ↓
User klik Start Realtime
      ↓
JavaScript memanggil api/generate_and_predict.php setiap 30 detik
      ↓
PHP membuat data sensor simulasi
      ↓
PHP menyimpan data ke MySQL
      ↓
PHP memanggil ai_model/predict.py
      ↓
Python membaca model.pkl, scaler.pkl, label_encoder.pkl
      ↓
Python menghasilkan prediksi
      ↓
PHP menyimpan hasil prediksi
      ↓
Dashboard diperbarui otomatis
```

## 23. Status Project

Project ini merupakan prototipe pembelajaran untuk integrasi:

```text
PHP Web Application
MySQL Database
Python AI Inference
IoT Sensor Simulation
Realtime Dashboard
```


