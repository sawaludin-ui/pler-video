# Audit visual kepala Kori platinum — baseline v3

## Scope dan metode

Audit read-only model; satu-satunya berkas yang dibuat adalah laporan ini. Shared task task-3. Referensi identitas adalah Kori platinum, bukan contoh karakter oranye (contoh oranye hanya standar kualitas). Tidak ada skor persentase kemiripan. Semua koordinat berikut **estimasi manual dari gambar yang dibaca dengan read_image**, bukan hasil segmentasi otomatis; toleransi sekitar ±4–8 px untuk hero/v3, ±2–4 px untuk turnaround kecil. Origin kiri-atas; x ke kanan, y ke bawah. Angka adalah landmark panduan untuk implementasi, bukan ground truth subpixel.

Panduan yang dibaca: [Reference Image Match Workflow](<../skills-reference/references/reference-image-match.md>) dan [Visual Match Checklist](<../skills-reference/references/visual-match-checklist.md>). Terapkan camera match dahulu, silhouette sebelum detail, render pembanding sesudah setiap perubahan besar. Permintaan TUAN untuk kepala dikerjakan satu per satu lebih penting daripada mengejar batas iterasi cepat.

Bukti visual yang dibaca:
- [Hero](<../../kori-hero.jpg>): 896×1200, acuan utama front dan pencahayaan.
- [Turnaround depan](<../../turnaround/01-depan.png>), [tiga-perempat](<../../turnaround/02-tiga-perempat.png>), [samping](<../../turnaround/03-samping.png>): masing-masing 312×768.
- [V3 depan](<../../kori-v3-front.png>): 896×1200; [V3 closeup](<../../kori-v3-closeup.png>): 1000×1000; [V3 samping](<../../kori-v3-side.png>): 672×900.

## 1. Framing: pisahkan translasi dari perubahan geometri

| Landmark | Hero 896×1200 | V3 front 896×1200 |
|---|---:|---:|
| Puncak band/kepala | (448,108) | (448,69) |
| Garis kelopak atas | y≈417 | y≈375 |
| Pusat mata kiri/kanan layar | x≈360 / 538 | x≈361 / 534 |
| Batas dagu | y≈568 | y≈533 |
| Batas luar headset | x≈195…700 | x≈177…718 |
| Ujung poni tengah terdalam | (452,401) | (443,344) |

**Penting:** crown-to-eyelid hero ≈309 px, v3 ≈306 px. Tinggi kepala/rambut bukan seluruhnya terlalu besar; head v3 terutama bergeser ke atas ≈40 px. Untuk overlay diagnosis kepala saja, mulai dengan translasi v3 +40 px pada y dan hampir tanpa skala pada jarak mata. Jangan menerapkan +40 px ini langsung sebagai translasi seluruh model: framing badan dan kamera berbeda. Bandingkan kepala dalam crop yang diregistrasi ke pusat kedua mata dahulu.

Sesudah registrasi tersebut, ujung poni tengah v3 berada y≈384: masih perlu turun ≈17 px untuk mencapai hero y≈401. Sebaliknya helai tepi v3 y≈370+40≈410, target hero sekitar 395–404: tepi perlu naik ≈6–15 px. Koreksi ini **lokal**, bukan memanjangkan semua helai. Lebar total headset v3 ≈541 px vs target ≈505 px: kurangi sekitar 36 px total, atau ≈18 px per sisi bila center tetap.

## 2. Landmark hero untuk image-space hair

### Siluet dan aliran utama

| Elemen | Koordinat estimasi hero | Makna implementasi |
|---|---|---|
| Pusat asal helai/crown | (448,127) | Akar berkelompok, bukan setiap strand menyebar dari titik matematis identik |
| Siluet kiri atas | (322,157), (259,222), (235,292) | Kubah membulat, turun ke pelipis |
| Siluet kanan atas | (565,161), (625,224), (660,300) | Massa kanan sedikit lebih penuh daripada kiri |
| Ujung pelipis kiri | (279,404) | Overlap kecil di depan upper earcup |
| Ujung pelipis kanan | (603,394), (623,392) | Jangan jadi strip panjang rata sampai pipi |
| Tip pusat terpanjang | (452,401) | Bentuk ujung meruncing tetapi bulat, bukan segitiga datar |
| Tip sekunder kanan pusat | (479,390), (500,378) | Dua level berbeda; tidak semua sejajar |
| Tip kiri pusat | (418,389), (396,378) | Tepi lebih pendek, memecah simetri |
| Tip kiri lain | (370,384), (347,388), (312,392), (291,397) | Rangkaian tidak berjarak seragam |
| Tip kanan lain | (535,385), (556,376), (591,392) | Lebar dan panjang bervariasi |

Polyline berikut adalah **arah centerline perkiraan**, bukan polygon tepi final; gunakan kurva halus dengan handle yang mengikuti tangent. Akar terbenam di cap; cross-section pipih-lentikular, cembung lembut di muka dan makin tipis menjelang ujung.

1. Helai utama pusat yang terlihat menyapu: (448,133) → (435,205) → (439,278) → (462,335). Ini alur permukaan/helai tumpang-tindih yang berhenti sekitar y335, **bukan** tip siluet terendah.
2. Massa poni pusat di bawah/kanannya: (459,139) → (494,223) → (491,318) → (452,401). Inilah pusat panjang, dengan badan lebar dan ujung condong ke kiri dari bagian tengahnya. Hindari menyamakan alur nomor 1 dengan tip nomor 2.
3. Helai kiri pusat: (407,151) → (371,220) → (366,303) → (396,378); sebagian tepinya tertutup helai depan.
4. Helai kanan pusat: (491,149) → (538,220) → (550,305) → (535,385).
5. Helai luar kiri: (366,163) → (294,229) → (278,321) → (291,397).
6. Helai luar kanan: (543,169) → (607,238) → (623,327) → (603,394).

Kunci identitas: satu sweep pusat dengan groove berbentuk kurva, badan helai besar yang saling overlap, tip-tip sekunder berbeda ketinggian, cap tersembunyi. V3 mempunyai teeth frontal hampir identik dan garis seam panjang teratur yang membaca sebagai wig radial. Tambah variasi kurvatur/overlap dan asimetri, **bukan** menambah lebih banyak garis tipis. Tip v3 yang terpotong rata/bersegi harus menjadi ujung lentikular halus.

## 3. Mata, wajah, dan headset

| Elemen | Bukti perbedaan | Target implementasi |
|---|---|---|
| Bukaan mata | Hero garis atas y≈417, bawah sclera≈462; v3 atas≈375, bawah≈410 | Tinggi bukaan hero≈45 px vs v3≈35 px. Setelah registrasi mata, turunkan lengkung bawah sekitar 8–10 px; jangan menaikkan upper lid dan merusak ekspresi bored |
| Lebar mata | Hero kiri x≈306…400, kanan≈497…590; v3 kiri≈304…409, kanan≈487…592 | Sempitkan v3 sekitar 8–12 px per mata dengan center tetap; pertahankan iris sebagian tertutup upper lid |
| Kelopak | Hero upper lid tebal lembut dan hampir horizontal; v3 strip keras dengan sudut persegi dan lengkung agak naik | Round bevel di ujung; strip tetap hampir lurus, ujung kanan/kiri bukan sudut tajam |
| Lower lid | Hero batas lembut gelap/skin; v3 outline cokelat terlihat sebagai kurva grafis terpisah | Kurangi kontras outline bawah, blend ke kulit; jangan ring tebal 360° |
| Alis | Hero ada stroke tipis tertutup poni, y≈373–383 | Pastikan bukan hilang seluruhnya atau naik sehingga dahi terlalu terbuka |
| Hidung | Hero tonjolan kecil dengan bayangan hangat sekitar (451,470); v3 hampir tidak terbaca | Tambah volume lembut dan shadow lokal; jangan ujung hidung besar/realistis |
| Pipi/dagu | Hero pipi membulat lembut, dagu pendek; closeup v3 menunjukkan planar/faceted bands dan rahang lebih wedge | Smooth shading/normal dan tambah transisi geometri pipi-ke-dagu; nilai pada render samping, bukan tekstur flat frontal saja |
| Earcup | Hero x≈195…286 dan≈610…700, y≈373…521; v3≈177…264 dan≈633…718, y≈329…494 | Setelah y-registration, ukuran vertikal v3 masih sedikit lebih panjang; target tinggi cup sekitar148 px, ketimbang≈165 px. Dekatkan sisi dalam ke kepala, kecilkan separasi/lateral footprint |
| Tombol turquoise | Hero (211,413) / (685,413), diameter≈14 px | V3 tombol terlalu di pinggir luar dan pada profil tampil dekat tepi. Letakkan di permukaan disk, bukan di rim; profil target punya tombol di area atas-tengah disk |
| Band | Hero putih matte, arc rapat di atas cap, ketebalan frontal sekitar15–20 px | Hindari band terlalu tinggi/terpisah; jaga konektor vertical di atas cup tetap terlihat |

Warna platinum hero adalah ivory hangat dalam key light lembut, bukan putih clip. Palet secara visual: ivory rambut, kulit peach, iris abu-biru, pupil charcoal, headset off-white, accent turquoise. Tidak mencantumkan hex presisi karena belum melakukan sampling color-managed. V3 terlalu putih rata di kepala dan terlalu merah di samping pada render profil; red rim boleh ada di hero, tetapi jangan menenggelamkan bentuk rambut.

## 4. Turnaround: batasan volume, jangan hanya bagus frontal

- **Depan 312×768:** crown sekitar(173,80), akar rambut≈(174,92), tip pusat≈(175,261), upper lids≈y258, dagu≈y350. Poni pusat berada hampir sejajar garis kelopak, tidak mengambang jauh di atasnya. Haircuts hero dan sheet tidak identik piksel; gunakan hero untuk front utama, sheet sebagai batasan volume.
- **Tiga-perempat:** earcup kiri layar≈x44…120,y223…321; disk tidak setipis plat. Sweep poni depan tumpang-tindih jelas, bukan relief yang hanya terlihat di depan. Massa rambut tidak boleh masuk menembus band/cup pada rotasi.
- **Samping 312×768:** crown sekitar(169,89); profil rambut anterior≈x35,y210, belakang≈x302,y221; tip fringe depan≈(56,260); tip bawah belakang≈(207,337). Disk cup sekitarx123…216,y218…321, center≈(170,270); tombol turquoise≈(172,252), kira-kira18 px di atas center, **bukan** di tepi anterior disk.
- Profil referensi: rambut belakang membentuk bowl membulat dengan ujung luar bertingkat y≈277–290, lalu underlayer taper ke nape≈(207,337). V3 profil tampak ujung belakang lebih rata/berkelompok pada satu level dan underlayer terlalu tersamarkan. Bangun underlayer nape terpisah dari helai luar, tanpa membuatnya tampak seperti rambut panjang.
- Profil wajah referensi memiliki nose bump nyata di sekitar(52,293), bibir/permen di depan, dagu membulat sekitar(95,349). V3 wedge pipi/dagu lebih tajam dan hidung melebur menjadi garis slanted. Perbaiki profil sesudah rambut terkunci, jangan menyamakan hasil decal dengan volume wajah.

## 5. Urutan koreksi dan kriteria review

1. **Register kepala:** overlay front ke pusat kedua mata; catat transform kamera/crop. Jangan mengukur residual dari gambar full-body yang belum align.
2. **Satu massa poni pusat:** match root, alur groove, lebar, tip(452,401). Render front dan 3/4. Jangan langsung menyalin ke semua strand.
3. **Poni tetangga kiri lalu kanan:** ubah panjang lokal; hilangkan teeth seragam, tip persegi, dan gap gelap segitiga berulang. Render ulang tiap kelompok.
4. **Pelipis, bowl belakang, nape:** cocokkan profil dan clearance headset.
5. **Headset lalu mata/wajah:** baru disk width/height, tombol profil, lower eyelid, nose/pipi.

Target review yang diusulkan, bukan klaim hasil tercapai: setelah align mata, landmark besar rambut idealnya berada dalam sekitar5 px hero; bila meleset10 px atau lebih pada tip pusat/tepi, lanjut koreksi lokal. Periksa bahwa perbaikan front tidak merusak profil. Tidak ada PASS similarity saat ini: baseline v3 masih **PARTIAL**, terutama hair flow, eyelid aperture, headset footprint, dan facial volume. Simpan render front/3per4/side dengan kamera yang sama untuk setiap tahap agar audit berikutnya punya bukti delta nyata.
