# PLAN — Running Track Simulator (Final Project 3D Modelling)

> Aplikasi interaktif 3D (Opsi 1) berbasis **Unity**, dengan aset dari **Blender**.
> Tema: simulasi latihan lari di lintasan atletik: visualisasi gaya lari, simulasi pace, interval, dan strategi lomba.

---

## 1. Ringkasan Proyek

| Item | Isi |
|---|---|
| Nama (sementara) | **PaceLab 3D** (Running Track Simulator) |
| Jenis | Opsi 1: Aplikasi Interaktif 3D |
| Engine | Unity (LTS terbaru, template **3D URP**) |
| Modeling | Blender → export `.fbx` |
| Output | Build **WebGL** (utama) + **Windows .exe** (cadangan) |
| Tim | 3 orang |
| Target bonus +10% | Rigging karakter lengkap, AI sederhana (pelari lawan), procedural animation (lean/IK) |

**Ide utama:** user mengatur **pace, cadence, dan panjang langkah**, lalu karakter 3D berlari di lintasan 400 m sesuai angka itu. Gaya lari, kecepatan, dan waktunya realistis. Dari satu sistem inti itu dibuat 4 mode latihan.

---

## 2. Pemetaan ke Syarat Tugas

| Syarat PDF | Implementasi |
|---|---|
| ≥ 3 objek 3D buatan sendiri | Lintasan atletik, tribun, karakter pelari, cone, papan skor, gawang start/finish, bangku |
| Material & tekstur | Tartan merah, rumput, garis lane, beton tribun, baju pelari |
| Animasi objek/karakter | Pelari: idle, jog, run, sprint (rigging di Blender) |
| Kontrol navigasi pengguna | Kamera orbit/follow/samping, ganti sudut kamera, kontrol pace real-time |
| Antarmuka (menu, tombol, info) | Main menu, panel input, HUD, layar hasil |
| **Bonus**: Rigging lengkap | Armature penuh (spine, lengan, kaki, jari opsional) |
| **Bonus**: AI sederhana | Pelari lawan ber-FSM (strategi pace + stamina + kapan sprint) |
| **Bonus**: Procedural animation | Lean badan & panjang langkah dihitung dari kecepatan (Animation Rigging) |

---

## 3. Fitur / Mode Aplikasi

### 3.1 Form Visualizer (Visualisasi Gaya Lari)
- Input: **pace**, **cadence**, **panjang langkah**. Kunci 2 variabel, variabel ke-3 dihitung otomatis.
- Mode *Auto*: cukup input pace, cadence & langkah diambil dari tabel default.
- Kamera: samping, depan, belakang, orbit, **slow-motion** (0.25×, 0.5×, 1×).
- Overlay data: kecepatan km/j & m/s, cadence, panjang langkah.
- **Perbandingan**: 2 pelari di lane bersebelahan dengan setelan berbeda.
- Feedback edukasi: peringatan overstriding / cadence rendah / kombinasi ideal.
- Opsional: jejak kaki di lintasan.

### 3.2 Pace Simulator
- Input pace + jarak (400 m, 800 m, 1 km, 5 km).
- Pelari berlari dengan waktu **real-time** (atau dipercepat 2×/4×/10×).
- HUD: waktu, jarak, pace saat ini, putaran ke-, split per putaran.

### 3.3 Interval Training
- Input: jumlah repetisi, jarak/waktu kerja, pace kerja, jarak/waktu recovery, pace recovery (atau jalan/diam).
  - Contoh: 6 × 400 m @ 4:00/km, recovery 200 m jog @ 7:00/km.
- Preset: 8×200 m, 6×400 m, 5×1000 m, 4×800 m.
- HUD: fase (WORK / RECOVERY), repetisi ke-n, timer fase, progress bar.
- Layar hasil: tabel per repetisi.

### 3.4 Race Strategy (vs AI)
- Pilih jarak (1600 m / 3000 m / 5000 m) & strategi pemain: **Even split, Negative split, Fast start, Custom per putaran**.
- 1–3 **pelari AI** dengan strategi berbeda.
- **Stamina**: lari di atas "pace ambang" menguras stamina. Saat stamina habis, pace turun paksa.
- AI memutuskan kapan menyusul & sprint akhir (lihat §6.5).
- Hasil: posisi finish, split per putaran tiap pelari, grafik pace sederhana.

### 3.5 UI Umum
- Main Menu → pilih mode, Settings (volume, kualitas grafis), Credits, Quit.
- Pause menu (Resume, Restart, Main Menu).
- Layar hasil (Retry, Menu).

---

## 4. Dasar Perhitungan

```
kecepatan (m/s)       = 1000 / detik_per_km
pace (detik/km)       = 1000 / kecepatan
kecepatan             = (cadence / 60) × panjang_langkah
panjang_langkah (m)   = kecepatan / (cadence / 60)
cadence (spm)         = kecepatan / panjang_langkah × 60
```

**Tabel default mode Auto** (pendekatan pelari rekreasi, *verifikasi dengan jurnal sebelum masuk PPT*):

| Pace | km/j | Cadence | Langkah |
|---|---|---|---|
| 8:00 | 7,5 | 160 | ~0,78 m |
| 6:00 | 10 | 168 | ~0,99 m |
| 5:00 | 12 | 172 | ~1,16 m |
| 4:00 | 15 | 178 | ~1,40 m |
| 3:00 | 20 | 190 | ~1,75 m |

Nilai di antaranya diinterpolasi linear.

**Feedback (aturan praktis, cek referensi):**
- cadence < 160 spm → "Cadence rendah, cenderung overstriding"
- langkah > ~0,9 × tinggi badan pada pace pelan → "Langkah terlalu panjang"
- selain itu → "Kombinasi wajar"

**Lintasan standar 400 m (IAAF):**
- 2 lintasan lurus @ 84,39 m, tikungan radius 36,50 m (tepi dalam).
- Lebar lane 1,22 m, total 8 lane.
- Garis lari lane 1 diukur 0,30 m dari tepi dalam → tepat 400 m.
- Lane n: radius garis lari = 36,50 + 0,30 + (n−1)×1,22 (jarak lane luar lebih panjang. Untuk simulasi cukup pakai lane 1, atau pakai stagger start).

---

## 5. Daftar Aset 3D (Blender)

> Detail lengkap (spesifikasi, metode, export, checklist): [ASSETS.md](ASSETS.md)

| # | Aset | Prioritas | Catatan |
|---|---|---|---|
| 1 | **Lintasan atletik 400 m** + lapangan rumput | WAJIB | Ukuran nyata (lihat §4). UV untuk tekstur tartan & garis lane |
| 2 | **Karakter pelari** | WAJIB | Low-poly, ±5–10k tris. Rigging lengkap |
| 3 | **Tribun penonton** | WAJIB | Modular (1 segmen diduplikasi) |
| 4 | Gawang start/finish + jam digital | Tinggi | Jam bisa menampilkan waktu (UI world-space) |
| 5 | Cone / marker jarak | Tinggi | Penanda 100 m / 200 m |
| 6 | Papan skor | Sedang | |
| 7 | Bangku, tiang lampu, pagar | Sedang | Dekorasi |
| 8 | Bendera / banner | Rendah | Bisa pakai Cloth (bonus physics) |

**Animasi karakter (Blender, tiap clip = 1 siklus gait = 2 langkah, loop mulus):**
- `Idle`
- `Walk` (untuk recovery jalan)
- `Jog` (~7:00/km)
- `Run` (~5:00/km)
- `Sprint` (~3:00/km)
- `Finish` / `Celebrate` (opsional)

> Catatan: model karakter **harus buatan sendiri** supaya dihitung sebagai objek pemodelan. Mixamo boleh dipakai sebagai referensi/dasar animasi, tapi bonus *rigging lengkap* butuh rig buatan sendiri.

**Aturan export FBX dari Blender:**
- Scale 1 unit = 1 meter, Apply Transform (Ctrl+A) sebelum export.
- Forward `-Z`, Up `Y`, centang *Apply Unit* & *Apply Transform*.
- Karakter: export armature + mesh, centang *Bake Animation*, satu FBX per karakter (semua action) atau satu FBX per clip.
- Penamaan: `SM_Track.fbx`, `SK_Runner.fbx`, `A_Runner_Jog.fbx` (SM = static mesh, SK = skeletal, A = animation).

---

## 6. Arsitektur Unity

### 6.1 Struktur Folder

```
Assets/
├── _Project/
│   ├── Art/
│   │   ├── Models/        (.fbx dari Blender)
│   │   ├── Animations/
│   │   ├── Materials/
│   │   └── Textures/
│   ├── Prefabs/           (Runner, Track, UI)
│   ├── Scenes/            (MainMenu, TrackScene)
│   ├── Scripts/
│   │   ├── Core/          (PaceMath, RunnerMotor, TrackPath)
│   │   ├── Modes/         (FormVisualizer, PaceSim, Interval, Race)
│   │   ├── AI/            (AIRunner)
│   │   ├── Camera/
│   │   └── UI/
│   └── Animator/          (Runner.controller)
└── Settings/              (URP assets)
Blender/                   (file .blend sumber, di luar Assets)
```

### 6.2 Script Inti

| Script | Tugas |
|---|---|
| `PaceMath` (static) | Semua rumus §4 + tabel default + format `mm:ss` |
| `TrackPath` | Jalur oval sebagai **Spline** (package `com.unity.splines`). Fungsi `GetPoint(distance)` & `GetTangent(distance)` untuk lane tertentu |
| `RunnerMotor` | Menyimpan `distance`, `speed`, `cadence`, `strideLength`. Tiap frame: `distance += speed × dt`, lalu set posisi/rotasi dari `TrackPath` |
| `RunnerAnimator` | Menerjemahkan speed/cadence ke parameter Animator (lihat §6.3) |
| `Stamina` | Komponen di pelari: drain/recover berdasarkan speed (lihat §6.5) |
| `WorkoutSegment` (data) | `{ jarak/waktu, targetPace, tipe: Work/Recovery }`. Interval & race = list segment |
| `WorkoutRunner` | Menjalankan list segment berurutan pada `RunnerMotor` |
| `ModeManager` | Load mode dari menu, set kamera & UI yang sesuai |
| `CameraRig` | Mode kamera: Follow, Side, Front, Orbit, Overview. Slow-mo via `Time.timeScale` |
| `HUD`, `ResultScreen`, `MainMenu`, `InputPanel` | UI (uGUI + TextMeshPro) |

> Kunci desain: **semua mode memakai `RunnerMotor` + `TrackPath` yang sama.** Mode hanya berbeda di cara menghasilkan list `WorkoutSegment` dan UI-nya.

### 6.3 Animator & Gaya Lari
1. **Blend Tree 1D** dengan parameter `Speed` (m/s): Idle (0) → Walk (1,5) → Jog (2,4) → Run (3,3) → Sprint (5,5).
2. **Kecepatan putar animasi mengikuti cadence**:
   - 1 clip = 2 langkah, jadi siklus/detik = `cadence / 120`.
   - Set parameter `AnimSpeed = (cadence / 120) × panjangClipDetik` (pakai *Multiplier* di state Blend Tree).
3. **Panjang langkah ≠ default** (user mengubah cadence/langkah manual): geser input `Speed` blend tree berdasarkan `strideLength` alih-alih kecepatan asli, supaya langkah lebar terlihat seperti run/sprint walau cadence rendah.
4. **Procedural (bonus)**, pakai package **Animation Rigging**:
   - *Multi-Rotation Constraint* pada spine → lean ke depan ∝ kecepatan (0°–10°).
   - Opsional: *Two Bone IK* kaki untuk menempel ke tanah.
5. Kaki "meluncur" (foot sliding) wajar terjadi. Atasi dengan mengkalibrasi threshold blend tree sampai kaki terlihat menapak.

### 6.4 Mode Interval & Race = List Segment
```
Interval 6×400 @4:00, rec 200 @7:00:
[Work 400m @240s/km, Rec 200m @420s/km] × 6
```
`WorkoutRunner` mengubah `targetSpeed` saat segment berganti. Kecepatan berubah halus (akselerasi ~1 m/s²), tidak loncat.

### 6.5 AI Pelari (Bonus AI Sederhana)
**Model stamina sederhana:**
- `thresholdSpeed` per pelari (misal setara pace 4:30/km).
- speed > threshold → stamina berkurang `k × (speed − threshold)²` per detik.
- speed ≤ threshold → stamina pulih pelan.
- stamina = 0 → speed maksimum dipaksa turun ke 90% threshold.

**FSM AI:**
| State | Perilaku | Transisi |
|---|---|---|
| `Pacing` | Ikuti rencana strategi (even/negative/fast start) | → `Drafting` jika ada pelari di depan < 2 m |
| `Drafting` | Tempel di belakang pelari depan (hemat stamina sedikit) | → `Overtake` jika stamina > 50% & ada celah |
| `Overtake` | Naik pace +5% beberapa detik, pindah lane luar lalu kembali | → `Pacing` |
| `Kick` | Sprint akhir | Masuk saat sisa jarak < X m (X tergantung stamina: makin banyak stamina, makin awal) |
| `Fatigued` | Stamina habis, pace turun | → `Pacing` setelah pulih |

Tiap AI punya parameter berbeda (threshold, strategi, jarak kick) supaya hasil race bervariasi.

### 6.6 Package Unity yang Dipakai
- Universal RP (bawaan template)
- **Splines** (`com.unity.splines`)
- **Animation Rigging** (`com.unity.animation.rigging`)
- **TextMeshPro**
- **Cinemachine** (opsional, untuk kamera; bisa juga script manual)

---

## 7. Pembagian Tugas

| Anggota | Peran | Tanggung jawab utama |
|---|---|---|
| **A** | Environment Artist | Lintasan, tribun, props, material/tekstur, lighting scene, skybox |
| **B** | Character Artist & Animator | Model pelari, rigging, 5 clip animasi, Blend Tree, Animation Rigging |
| **C** | Programmer | `PaceMath`, `TrackPath`, `RunnerMotor`, mode, AI, UI, build |

Semua: testing, dokumentasi, PPT, video demo. Programmer bisa dibantu A di UI setelah environment selesai.

---

## 8. Langkah Pengerjaan (Step-by-step)

> Timeline diasumsikan **6 minggu**. Sesuaikan dengan deadline sebenarnya.

### Fase 0: Setup (Minggu 1, awal)
- [x] Sepakati nama, tema, & scope final (dokumen ini).
- [ ] Semua install **Unity Hub + versi Unity LTS yang sama persis** + modul *WebGL Build Support* & *Windows Build Support (Mono)*. *(Unity 6000.6.0f1 + WebGL & Linux; modul Windows belum: disk /home penuh)*
- [x] Install **Blender** (versi sama).
- [x] C buat project Unity (template **3D URP**), buat struktur folder §6.1.
- [x] Buat repo GitHub, tambahkan `.gitignore` Unity (template resmi GitHub) + **Git LFS** untuk `*.fbx *.blend *.png *.jpg *.psd *.wav *.mp3`.
- [x] Unity: *Project Settings → Editor → Asset Serialization = Force Text*, *Version Control = Visible Meta Files*.
- [ ] Undang semua anggota ke repo, tes clone & buka project di tiap laptop.

### Fase 1: Prototype Greybox (Minggu 1–2)
- **C:**
  - [x] `PaceMath` + unit test sederhana (5:00/km → 3,333 m/s, dll).
  - [x] Lintasan placeholder (plane + spline oval ukuran nyata) → `TrackPath`.
  - [x] `RunnerMotor` menggerakkan **kapsul** keliling lintasan sesuai pace.
  - [x] Verifikasi: pace 4:00/km → 1 putaran = **96 detik** (pakai stopwatch di HUD).
  - [x] HUD dasar (waktu, jarak, pace).
- **A:**
  - [x] Referensi foto lintasan & tribun.
  - [x] Blockout lintasan 400 m di Blender (ukuran sesuai §4), export ke Unity, cocokkan dengan spline.
- **B:**
  - [x] Referensi pose & siklus lari (video slow-mo pelari, samping).
  - [x] Modeling karakter pelari (base mesh).

**Milestone 1:** kapsul berlari keliling lintasan dengan waktu yang benar.

### Fase 2: Aset & Animasi (Minggu 2–3)
- **A:**
  - [x] Model final lintasan + UV, tekstur tartan, rumput, garis lane.
  - [x] Tribun modular, gawang start/finish, cone, papan skor, dekorasi.
  - [x] Material URP di Unity, lighting (Directional Light + skybox), bake/light probe jika perlu.
- **B:**
  - [x] Selesaikan model + UV + tekstur pelari.
  - [x] **Rigging lengkap** (Rigify atau armature manual), weight painting.
  - [x] Animasi: Idle, Walk, Jog, Run, Sprint (loop mulus, in-place / tanpa root motion).
  - [x] Export FBX, setup **Humanoid/Generic** di Unity, Animator Controller + Blend Tree.
- **C:**
  - [x] `WorkoutSegment` + `WorkoutRunner`.
  - [x] **Mode Pace Simulator** lengkap.
  - [x] **Mode Interval** lengkap (preset + custom).
  - [x] `CameraRig` (follow, side, front, orbit, overview).

**Milestone 2:** karakter asli berlari di lintasan asli, Pace Sim & Interval jalan.

### Fase 3: Form Visualizer & Gaya Lari (Minggu 3–4)
- **B + C:**
  - [x] `RunnerAnimator`: cadence → AnimSpeed, stride → blend (§6.3).
  - [x] Kalibrasi threshold blend tree supaya kaki tidak meluncur.
  - [x] Animation Rigging: lean spine ∝ kecepatan (**bonus procedural**). *(diganti animasi procedural di Blender: IK kaki, lean, puntiran badan; lihat RUNNER.md)*
- **C:**
  - [x] Panel input 3 slider + toggle kunci + mode Auto.
  - [x] Overlay data + feedback edukasi.
  - [x] Slow-motion & kamera samping.
  - [x] Mode perbandingan 2 pelari.
- **A:**
  - [x] Polish environment, particle debu langkah + confetti finish + bendera Cloth (`Scripts/Fx/`).

**Milestone 3:** Form Visualizer berfungsi, perbedaan gaya lari terlihat jelas.

### Fase 4: Race Strategy & AI (Minggu 4–5)
- **C:**
  - [x] Komponen `Stamina`.
  - [x] Strategi pemain (even, negative, fast start, custom per putaran).
  - [x] `AIRunner` FSM (§6.5), 3 AI dengan parameter berbeda.
  - [x] Multi-lane (pindah lane saat overtake).
  - [x] Layar hasil: posisi, split, grafik HR/laktat/split (UI Toolkit `Painter2D`, `LineChart.cs`).
- **A:**
  - [x] Variasi warna/baju pelari AI (material variant).
  - [ ] UI art: ikon, font, warna tema.
- **B:**
  - [ ] Animasi Finish/Celebrate (opsional).
  - [x] Bantu QA animasi di semua mode.

**Milestone 4:** semua 4 mode selesai (feature complete).

### Fase 5: UI, Polish & Build (Minggu 5–6)
- [x] Main Menu, Settings, Pause, Credits.
- [x] Audio: langkah kaki (sinkron cadence), ambience stadion, bunyi peluit/start (procedural, tanpa file pihak ketiga: `ProceduralAudio.cs`).
- [x] Optimasi untuk WebGL (tekstur ≤ 2K, kompresi, matikan shadow berat).
- [~] **Build WebGL** (host di itch.io atau GitHub Pages) + **build Windows .exe**. *(WebGL live di https://fatihkuliah.github.io/PaceLab3D/; Linux di `Builds/`; .exe menunggu modul Windows)*
- [ ] Testing di laptop selain milik pembuat. Perbaiki bug.
- [x] README di GitHub (deskripsi, cara main, screenshot, link build).

### Fase 6: Luaran & Presentasi (Minggu 6)
- [ ] Rekam **video demonstrasi** (OBS), 3–5 menit, tampilkan semua mode + proses di Blender.
- [ ] Susun **PPT** (§10).
- [ ] Kumpulkan semua luaran (§9).
- [ ] Latihan presentasi 10–15 menit + siapkan video cadangan kalau demo live gagal.

---

## 9. Checklist Luaran

- [ ] **File proyek**
  - [x] Semua file `.blend` (dikumpulkan & ada di repo, folder `Blender/`)
  - [x] Link **GitHub** project Unity
- [ ] **Video demonstrasi** (.mp4)
- [ ] **PPT akhir**
- [ ] **Produk akhir**: build **WebGL** (link) dan/atau **.exe** (zip)

---

## 10. Outline PPT (10–15 menit)

1. Judul, nama anggota, NRP
2. **Deskripsi proyek**: latar belakang (latihan lari & pentingnya pace), tujuan, target pengguna
3. Fitur & 4 mode aplikasi
4. Dasar teori: pace, cadence, panjang langkah (rumus + tabel + sumber)
5. **Proses pembuatan model 3D**: referensi → blockout → modeling → UV → tekstur (screenshot Blender, wireframe, poly count)
6. **Proses pembuatan animasi**: rigging, weight paint, siklus lari, Blend Tree, procedural lean
7. Implementasi Unity: arsitektur script, spline lintasan, AI FSM, stamina
8. **Hasil & pembahasan**: screenshot/demo tiap mode, uji akurasi (pace 4:00 = 96 s/putaran), perbandingan gaya lari
9. Fitur bonus yang diterapkan (rigging, AI, procedural)
10. **Kendala yang dihadapi** & solusinya (isi selama pengerjaan, catat dari sekarang!)
11. **Kesimpulan** & pengembangan ke depan
12. **Daftar pustaka**
13. Demo live / video

---

## 11. Risiko & Mitigasi

| Risiko | Mitigasi |
|---|---|
| Animasi kaki meluncur / tidak sinkron | Clip in-place, kalibrasi threshold, uji dari kamera samping sejak awal |
| Rigging/weight painting makan waktu | Mulai rigging paling lambat minggu 2. Cadangan: Rigify |
| Konflik merge scene Unity | Satu scene hanya diedit satu orang. Pakai prefab. Force Text serialization |
| Repo bengkak | Git LFS sejak commit pertama |
| Build WebGL gagal / lambat | Tes build WebGL di akhir **tiap fase**, jangan hanya di akhir |
| Versi Unity beda antar anggota | Kunci versi di Fase 0, tulis di README |
| Scope terlalu besar | Prioritas: Pace Sim + Interval + Form Visualizer = **inti**. Race/AI = bonus, kerjakan setelah inti stabil |
| Laptop Linux (CachyOS) | Unity Hub via AUR/Flatpak. Kalau bermasalah, anggota lain yang melakukan build Windows |

**Prioritas jika waktu mepet (urut):**
1. Lintasan + pelari beranimasi + Pace Simulator + HUD + Main Menu → **syarat minimal terpenuhi**
2. Interval Training
3. Form Visualizer (+ procedural lean)
4. Race Strategy + AI
5. Polish (audio, jejak kaki, dekorasi)

---

## 12. Referensi yang Perlu Dicari (untuk Daftar Pustaka)

- [x] Jurnal biomekanika: hubungan cadence, panjang langkah, dan kecepatan lari
- [x] Jurnal/artikel: cadence & overstriding / risiko cedera
- [ ] Standar lintasan World Athletics (IAAF) *Track and Field Facilities Manual*
- [ ] Prinsip latihan interval & strategi pace (even vs negative split)
- [ ] Dokumentasi Unity: Splines, Animation Rigging, Blend Tree, URP
- [ ] Dokumentasi Blender: Rigify, export FBX
- [ ] Sumber aset audio/tekstur gratis (cantumkan lisensi)

---

## 13. Log Kendala (isi selama pengerjaan → bahan slide "Kendala")

| Tanggal | Kendala | Solusi | Oleh |
|---|---|---|---|
| | | | |
