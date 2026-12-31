# Changelog

## Belum dirilis

- Contoh penjangkaran kepala rantai `examples/anchor_head.py`:
  alat mandiri stdlib yang memeriksa ulang hash tiap receipt,
  sequence, tautan `previous_hash`, dan marker dobel dari skema
  tertulis, lalu mencetak catatan jangkar JSON/Markdown untuk
  diterbitkan di tempat publik bertanggal. Rantai tidak sah
  ditolak, bukan dijangkar. Batas jujur: jangkar membuktikan
  rantai sudah ada saat diterbitkan, bukan keabsahan tanda
  tangan HMAC yang butuh kunci pemilik.
- Contoh semenit `examples/cerita-basi.py`: hasil lama yang dipakai
  ulang ketahuan dari marker dobel, jalan benar dengan marker baru,
  dan isi receipt yang diubah diam-diam. Marker didokumentasikan
  sebagai nonce sekali pakai dari pemberi tugas.
- Koreksi jujur: CI belum aktif di GitHub, file workflow belum
  terpush, jadi klaim CI di entri v0.1.0 di bawah diluruskan.

## v0.1.0

Rilis pertama.

- Library Python stdlib murni: buat, tandatangani, verifikasi receipt,
  audit rantai.
- Receipt mengikat hash brief, marker kesegaran unik, hash hasil,
  daftar bukti link/file/catatan, status, waktu, dan hash receipt
  sebelumnya.
- Tanda tangan HMAC-SHA256, kunci dari environment `AGENT_RECEIPT_KEY`.
- CLI: `init`, `add`, `verify`, `audit`, `export` JSON dan Markdown.
- Audit mendeteksi isi berubah, rantai putus, sequence melompat,
  urutan ditukar, marker dobel, waktu mundur, bukti hilang, kunci salah.
- Demo verifikator browser statis tanpa server.
- Skema terdokumentasi, contoh receipt dan rantai fiktif, 22 tes.
  (CI GitHub Actions belum aktif, file workflow belum terpush.)
