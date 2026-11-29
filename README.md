# Flight-Smart

Flight-Smart adalah aplikasi web yang membantu calon penumpang memahami pola harga tiket dan memilih waktu pembelian yang lebih aman. Aplikasi ini memecahkan masalah sulitnya membaca perubahan harga penerbangan dengan menyediakan analitik rute, simulasi kondisi tiket, dan chatbot perjalanan.

## Fitur utama

- Vonis waktu terbaik membeli tiket berdasarkan rute dan kelas penerbangan.
- Halaman analitik dengan grafik tren harga, harga per maskapai, dan harga per jam berangkat.
- Simulasi estimasi harga berdasarkan maskapai, transit, dan sisa hari sebelum berangkat.
- Flight-Bot untuk pertanyaan tentang rute, waktu pembelian, dan aturan umum penerbangan.

## Teknologi

- Flask
- pandas
- scikit-learn: K-Means, Random Forest, TF-IDF, dan cosine similarity
- Chart.js
- Tailwind CSS
- SQLite

## Struktur folder

```text
.
├── app.py
├── core/
│   ├── chatbot_engine.py
│   ├── data_manager.py
│   └── database.py
├── data/
│   └── Clean_Dataset.csv
├── static/
│   ├── img/
│   └── js/
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── dashboard.html
│   ├── chat.html
│   └── 404.html
└── themes/
    └── flight.json
```

## Instalasi dan menjalankan

```bash
python -m venv venv
```

Aktifkan virtual environment, lalu pasang dependensi:

```bash
pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000` di browser.

## Dataset

Dataset berasal dari data penerbangan domestik India pada `data/Clean_Dataset.csv` (dataset Flight Price Prediction yang digunakan proyek). Harga menggunakan INR. Saat startup, aplikasi mengambil sampling 15.000 baris agar setiap kombinasi rute dan kelas memiliki representasi yang seimbang.

Untuk mengganti dataset, timpa file `data/Clean_Dataset.csv` dengan dataset baru yang memiliki kolom sesuai kebutuhan aplikasi, lalu restart aplikasi.

## Flight-Bot

Flight-Bot menggunakan dua lapis respons:

1. **Query dataset** mendeteksi entitas seperti kota, kelas, dan maskapai, lalu mengambil ringkasan langsung dari data penerbangan.
2. **TF-IDF + cosine similarity** mencocokkan pertanyaan dengan pola intent pada `themes/flight.json` jika tidak ada entitas dataset yang cukup.

Mode Belajar menampilkan metode dan skor yang digunakan untuk menghasilkan jawaban bot, termasuk pada pesan lama yang dimuat dari riwayat sesi.

## Batasan

Hasil analitik dan simulasi adalah estimasi berdasarkan pola data, bukan harga tiket aktual. Aturan bagasi dan check-in dapat berbeda menurut maskapai. Riwayat chat hanya berlaku untuk sesi browser saat ini.

## Screenshot

Tambahkan tiga screenshot aplikasi pada bagian berikut:

1. `![Beranda](docs/screenshots/beranda.png)`
2. `![Analitik dan simulasi](docs/screenshots/dashboard.png)`
3. `![Flight-Bot](docs/screenshots/chat.png)`
