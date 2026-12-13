# ORNA Outfit Lab

Setiap hari sistem ini mengambil item dari toko-toko UGC Roblox referensi, lalu meracik **30 ide outfit** dari campuran bahan beberapa toko berbeda. Tiap outfit disertai papan referensi dan prompt yang siap dikirim ke ChatGPT, Google Flow, atau Gemini untuk dibuatkan mockup 4 sisi.

**Dashboard:** buka GitHub Pages repo ini.

## Cara pakai harian
1. Buka dashboard, lalu pilih outfit yang menarik.
2. Klik **Kirim ke AI**. Papan dan prompt otomatis tersalin, lalu tab AI terbuka. Tempel di sana (Ctrl/Cmd+V).
3. Salin gambar hasil AI, lalu tempel di **Langkah 2** pada kartu. Hasil tersimpan di browser itu.

## Mengatur
| Mau apa | Caranya |
|---|---|
| Arahkan hasil ("motif sapi, pink") | Isi **Keinginanku** di dashboard. Teks langsung masuk ke prompt. Klik **Racik ulang** supaya bahannya juga dipilih ulang. Bisa juga ditulis permanen di `config/keinginan.txt`. |
| Tambah toko | Kolom **Tambah toko** di dashboard, atau edit `config/stores.json` |
| Matikan toko sementara | Tambahkan `"nonaktif": true` pada toko itu di `config/stores.json` |
| Tambah tema / twist | Edit daftar `tema` dan `twist` di `config/settings.json` |
| Lebih condong ke tren atau eksperimen | Ubah `slot_kejutan` dan `bobot` di `config/settings.json` |
| Ubah jam jalan | Ubah `cron` di `.github/workflows/daily.yml` (waktu UTC) |

## Cara meracik
- Skor item dihitung dari kecepatan kenaikan favorit (dibanding pengambilan sebelumnya), ditambah bonus untuk item baru, motif yang jarang dipakai, kecocokan tema, dan kecocokan dengan keinginanmu.
- Item dipilih lewat undian berbobot, bukan diurutkan dari skor tertinggi. Tiap outfit memakai bahan dari minimal 3 toko berbeda.
- Ada cooldown untuk item (10 hari), motif (tidak boleh 2 hari berturut-turut), kombinasi (30 hari), tema, dan twist.
- Dari 10 outfit per hari, 30 outfit per hari dengan mode bercampur: lagi naik, terpopuler, terbaru, acak, dan kejutan.

## Gaya hasil
Prompt mesh meminta render **abu-abu muda polos seperti mesh tanpa tekstur** (sekitar #D6D6D6). Semua detail diwujudkan lewat bentuk 3D, bukan warna. Ada dua prompt per outfit: **warna** (`template_prompt_warna`) dan **abu mesh** (`template_prompt_mesh`), keduanya bisa diubah di `config/settings.json`.

## Pecah 4 sisi
Gambar hasil AI yang ditempel di kartu otomatis dipotong jadi 4 file (front, back, left, right). Untuk gambar lain, pakai panel **Pecah gambar 4 sisi** di dashboard. Semua diproses di browser, tanpa upload ke mana pun.

## Hasil generate
Tab **🖼️ Hasil generate** di dashboard berisi semua gambar hasil AI dalam bentuk utuh (belum dibagi 4), dengan tombol Download utuh, Pecah 4, dan Lihat outfit. Hasil buatan bot juga tersimpan di folder Drive **ORNA Outfit Lab - Hasil AI**. Tombol **📁 Buka folder Drive** ada di bagian atas dashboard.

## Aksesoris (manual)
Tab **💍 Aksesoris** di dashboard berisi 30 set, masing-masing berisi 4 aksesoris dari slot berbeda (topi/kepala, wajah, leher, bahu, depan, punggung, pinggang). Bahannya diambil dari aksesoris terlaris & terfavorit di katalog Roblox, tanpa item buatan akun resmi Roblox.
- Racikan baru hanya dibuat saat tombol **🎲 Racik aksesoris baru** diklik (workflow `acc.yml`), tidak terjadwal.
- Daftar top diperbarui otomatis setiap 3 hari, atau langsung kalau kotak "Ambil ulang daftar top" dicentang.
- Pengaturan slot, jumlah set, dan template prompt ada di `config/accessories.json`.
