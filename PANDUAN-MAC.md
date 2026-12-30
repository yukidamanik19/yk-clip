# YK Clip di Mac

Klik dua kali **Buka YK Clip.command**. Aplikasi menggunakan http://127.0.0.1:27888 dan membaca OPENAI_API_KEY dari Terminal. Hentikan dengan Ctrl+C di Terminal.

## Mencoba profil

1. Pilih video lokal yang memiliki dialog, atau masukkan URL. Untuk uji pertama, gunakan video pendek. Bila memakai YouTube, aktifkan unduhan pratinjau jika ingin analisis visual dan belum punya video sumber di cache.
2. Pilih profil di panel Profil kreator. Gunakan kolom fokus untuk menjelaskan gimik, istilah atau peristiwa khusus. Jika wajah dalam layar kecil, pilih sudut facecam secara manual.
3. Biarkan durasi Auto untuk memberi ruang bagi klip reaksi singkat. Profil Windah dan Reaction mendukung target mulai 8 detik di mode Auto.
4. Pilih jumlah kandidat untuk review Vision. Nilai awal nol. Opsi ini tersimpan di browser. Saat diaktifkan, layanan OpenAI menerima satu rangkaian gambar berisi hingga enam frame per kandidat dan potongan transkrip. Analisis teks juga memakai API dan biayanya terpisah.
5. Tinjau jumlah frame dengan wajah, catatan editor dan peringatan pada hasil. Skor adalah prioritas editorial, bukan probabilitas viral. Label jeda melindungi batas saat render terpisah di server.

## Penyimpanan dan batasan

SQLite di .runtime/studio.sqlite menyimpan checkpoint pemindaian 120 detik, respons teks, review dan hasil proyek. Ulangi input serta setelan yang sama untuk memanfaatkan cache setelah gangguan. Pekerjaan tidak otomatis dimulai kembali. Media upload sementara dapat perlu diunggah ulang. Cache SQLite kedaluwarsa setelah tujuh hari dan dibersihkan saat penulisan berikutnya. Riwayat browser terpisah. Pratinjau YouTube di .runtime/preview dibersihkan saat unduhan berikutnya setelah tujuh hari. File sumber maksimal 4 GB untuk upload. File pratinjau tergantung ketersediaan format dan izin akses.

Pemindaian satu frame per detik bisa melewatkan reaksi singkat. Sinyal wajah mengukur perubahan visual, bukan emosi. Video tetap membutuhkan dialog atau subtitle manual. Tanpa video yang bisa dibaca, sistem memakai transkrip. Untuk Twitch, pemindaian memerlukan video master lokal. Hindari pembaruan otomatis yang menimpa modifikasi lokal.

## Pengujian

Gunakan venv/bin/python -m unittest discover -s tests dan venv/bin/python scripts/benchmark_studio.py. Untuk pengukuran manual, tambahkan dua argumen berupa JSON daftar klip (start_time, end_time dalam detik) dan JSON daftar angka detik yang ditandai editor. Benchmark menghitung cakupan titik waktu, presisi maksimal sepuluh pilihan pertama, dan duplikat. Benchmark tidak mengukur selera humor penonton.

Model MediaPipe disimpan di .runtime/face.task dan tidak dilacak Git. Jika memindahkan instalasi, salin juga file tersebut. Sumber model https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task

## Aksi di pratinjau tahap 3

Gunakan panah kiri dan kanan untuk berpindah, Spasi untuk memutar atau menjeda, M untuk menandai dan T untuk membuka Trim. Saat mengetik, menggunakan pengatur waktu, atau membuka dialog, pintasan ini tidak aktif. Tombol Spasi saat fokus pada tombol mengikuti perilaku bawaan browser.

**Unduh klip asli** mengambil rentang waktu aktif tanpa tata letak, judul atau subtitle tambahan. **Render & unduh klip ini** menggunakan pengaturan studio hanya pada klip yang tampil walaupun tidak ditandai. Jika browser memblokir unduhan otomatis, gunakan tautan MP4 pada hasil render. **Render pilihan** mengikuti daftar centang di tahap 2 dan 3. Jika mode kompilasi aktif, tombol ini berubah menjadi **Gabung & render**.

## Subtitle Studio di Apple Silicon

Gunakan Auto Detect atau VideoToolbox. Pada pratinjau, tunggu proses subtitle lokal selesai atau tekan **Siapkan subtitle sekarang**. Draf disimpan di browser sesuai video, rentang waktu, sumber, bahasa, pemisahan vokal, dan kamus. Mengganti pengaturan atau melakukan trim menghasilkan draf lain. Klip yang belum memiliki draf diproses ketika Anda menekan render.

- **Whisper** menggunakan Large-v3 Turbo melalui MLX. Demucs memisahkan vokal hanya untuk transkripsi. Nonaktifkan jika suara yang pelan atau teriakan ikut hilang.
- **Caption video** memakai timing per kata bila tersedia. Jika tidak tersedia, aplikasi memakai Whisper dan menampilkan pemberitahuan.
- **Kamus kreator** menerima nama dan istilah yang dipisahkan koma. Gunakan preset Windah atau kosongkan untuk kreator lain.
- **Koreksi OpenAI** mengirim hanya daftar kata dan kamus ke GPT-4o mini menggunakan API berbayar. Tinjau perubahan berwarna hijau dan pilih **Urungkan** bila perlu.
- Waktu dihitung sejak awal klip dalam detik. Gunakan ▶ untuk memeriksa kata. Hindari rentang yang bertumpuk. Render terpisah dan kompilasi memakai draf yang sama.

Model berada di folder .cache aplikasi. Untuk memasang ulang model pada Mac baru setelah dependensi terpasang, jalankan `venv/bin/python scripts/setup_studio_speech.py` dari direktori proyek.

## Auto AI Subtitle Correction

Pada Auto Clipper, buka editor subtitle dan pilih **Pengaturan koreksi**. Ketujuh pilihan aktif secara default dan tersimpan di browser. Pilih klip lalu tekan **Render selected**. Proses yang sama berlaku untuk render satu klip dan kompilasi melalui server lokal. Membuka preview saja tidak memanggil OpenAI.

Saat render, aplikasi memeriksa tiap draf. Teks, kamus, dan indeks kata yang dilindungi dikirim ke GPT-4o mini bila diperlukan. Biaya API berlaku. Waktu kata tetap sama. Anda bisa menonaktifkan perlindungan bahasa gaul, campuran bahasa, ekspresi dan pengulangan, atau suntingan manual secara terpisah. Jika API gagal, draf terakhir dipakai dan ditandai dalam **Hasil koreksi**. Nonaktifkan pilihan lanjut otomatis untuk menghentikan antrean jika koreksi gagal.

Cache berlaku di browser yang sama. Mengubah tampilan subtitle, warna, atau watermark tidak membatalkan cache. Mengedit kata atau mengubah aturan koreksi memicu pemeriksaan baru. Tombol **Koreksi OpenAI** meminta pemeriksaan ulang secara manual. Nonaktifkan Auto AI untuk merender draf yang ada tanpa pemeriksaan tambahan.

## AI Comedy Compilation

1. Di Studio, pilih beberapa klip dari satu sumber. Di bagian mode ekspor pilih **AI Comedy Compilation**. Tombol **Comedy Director** pada preview membawa Anda ke panel ini. Render satu klip biasa tetap memakai pengaturan Studio biasa.
2. Isi kreator dan pilih durasi minimum, target, maksimum. Nilai awal 10, 15 dan 20 detik berlaku per klip. Klip pendek tidak dipanjangkan. Aktifkan **Tahan reaksi diam** untuk memberi ruang setelah punchline.
3. Pilih caption meme, dialog atau keduanya. Mode ini memakai potongan facecam di atas dan gameplay di bawah, terpisah dari framing biasa. Intro hitam bisa memakai suara Damayanti macOS. Durasi intro mengikuti narasi jika lebih panjang. Ganti judul bila game belum dikenali.
4. Atur jeda hitam dan efek getar, senyap atau unggah audio sendiri hingga 8 MB. Aplikasi memakai maksimal dua detik pertama. Klik **Buat timeline**. OpenAI menerima judul, teks dan angka analisis momen. Penyusunan dan penulisan ulang caption dapat dikenakan biaya API. Jika OpenAI mati atau gagal, periksa urutan dan caption lokal.
5. Waktu trim dan punchline dihitung dari awal masing-masing klip. Geser kartu atau gunakan panah. Edit caption, atur kamera, lalu cek **Preview klip**. Kunci klip untuk mempertahankannya saat menyusun ulang. Mengubah pilihan sumber membuka draf lain. Susun ulang setelah mengubah pengaturan analisis, bahasa atau transkrip. Klip yang dihapus dari timeline dapat muncul kembali saat menyusun ulang dari pilihan awal.
6. Klik **Render & preview kompilasi** lalu **Unduh MP4**. Ini satu file yang sama. Jika diedit lagi, render kembali. Cache lokal berumur lebih dari 24 jam dibersihkan saat memulai pekerjaan lain. Simpan MP4 ke folder unduhan.

### Urutan dan caption pendek

Pilih **Waktu · awal → akhir** di Studio atau **Kronologis** di Recommended Clips. Preview, daftar pilihan, antrean batch dan kompilasi mengikuti waktu sumber. Pilih **Skor · tertinggi dulu** untuk mengutamakan skor. Kedua pilihan menonaktifkan pengurutan ulang AI. Kembali ke **Bawaan / AI Comedy** untuk mengatur urutan sendiri atau melalui AI.

Caption otomatis berisi 2–3 kata dan satu emoji dari 😭 🤣 😹 😸 saat Emoji aktif. Untuk draf lama gunakan **Ringkas caption lama**. Periksa hasilnya karena fitur lokal ini mengambil tiga kata pertama. Kunci caption yang ingin dipertahankan sebelum meringkas. **Tulis ulang dengan AI** membuat caption baru sesuai konteks klip.

### Intro dengan narasi laki-laki

Di **Caption & pembuka**, aktifkan **Intro hitam** lalu pilih **Suara intro → Pemuda datar · AI · 1,35×**. Isi judul dan klik **Preview intro**. Judul dibaca otomatis saat render kompilasi. Durasi intro mengikuti narasi jika lebih panjang dari durasi yang dipilih.

OpenAI menerima teks judul saat suara dibuat. TTS dikenakan biaya terpisah dari analisis klip. Suara disimpan sementara di Mac dan dipakai kembali untuk judul sama selama cache tersedia. Pilihan Damayanti memakai suara lokal macOS. Beri tahu penonton bahwa suara narator dibuat dengan AI, misalnya melalui deskripsi unggahan.

### Meme · Referensi Windah

Di **Caption & pembuka → Suara intro**, pilih **Meme · Referensi Windah**. Gunakan **Pakai judul & suara asli** untuk memasang judul “Windah Mount Sumbing”, rekaman lokal dari video referensi, dan durasi 2 detik. Tombol ini mengganti judul intro. File lokal berada di `.runtime/intro-mount-sumbing.wav`.

Untuk judul lain, aplikasi memakai TTS OpenAI dan mengatur tempo serta kontur nada di Mac dengan Praat. Teks judul dapat dikenai biaya TTS jika belum tersimpan. Rekaman referensi tidak dikirim. Durasi mengikuti panjang ucapan, dengan jeda awal sekitar 0,19 detik dan jeda akhir sekitar 0,65 detik. Klik **Preview intro** untuk mendengar hasilnya. Preset **Pemuda datar** tetap tersedia.
