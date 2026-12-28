# PaceLab 3D: Running Track Simulator

Final Project **Permodelan 3D**. Aplikasi interaktif 3D (Unity) untuk simulasi latihan lari di lintasan atletik 400 m: visualisasi gaya lari (pace / cadence / panjang langkah), pace simulator, training mode (13 metode latihan bersumber), dan race strategy melawan AI, lengkap dengan data ala jam lari (HR, zona, laktat, VO2, kalori, TRIMP, running dynamics).

**Coba langsung di browser (WebGL):** https://fatihkuliah.github.io/PaceLab3D/

**Video demo:** https://youtu.be/rmXkpEzFHKY

Rencana lengkap: [Notes/PLAN.md](Notes/PLAN.md)

## Tim

| Nama | NRP |
|---|---|
| Muhammad Fatih Al Fawwaz | 5054241007 |
| Muhammad Hisyam Al Arby | 5054241006 |
| Arya Pratama Rhama Putra | 5054241026 |

## Luaran Final Project

| Luaran | Lokasi |
|---|---|
| File Blender (`.blend`) + skrip modeling & animasi | [Blender/](Blender/) |
| Project Unity | [PaceLab3D/](PaceLab3D/) |
| Produk akhir (WebGL) | https://fatihkuliah.github.io/PaceLab3D/ |
| PPT presentasi (+ PDF) | [ppt/PaceLab3D_Presentasi.pptx](ppt/PaceLab3D_Presentasi.pptx) · [PDF](ppt/PaceLab3D_Presentasi.pdf) |
| Video demonstrasi | https://youtu.be/rmXkpEzFHKY |

## Menjalankan

Buka scene `Assets/_Project/Scenes/TrackScene.unity`, lalu tekan Play. Scene bisa dibangun ulang dari aset lewat menu **PaceLab > Build Track Scene**.

**Build** (`File > Build Profiles`, output ke `Builds/`, tidak di-commit):
- **WebGL**: kompresi Gzip + *Decompression Fallback* (jalan di hosting statis seperti GitHub Pages / itch.io tanpa setelan header). Jalankan lokal: `python3 -m http.server` di folder build, buka `http://localhost:8000`.
- **Linux** (`.x86_64`) dan **Windows** (`.exe`, butuh modul *Windows Build Support (Mono)* di Unity Hub).
- Lagu latar tidak disimpan di repo, tapi ikut ter-build bila file-nya ada di `Assets/_Project/Audio/Resources/Music/`.
- Deploy ke GitHub Pages: salin isi `Builds/WebGL/` + file kosong `.nojekyll` ke branch `gh-pages` (tanpa LFS), Pages diarahkan ke branch itu.

| Mode | Isi |
|---|---|
| Form Visualizer | Atur pace / cadence / langkah (2 diatur, 1 dihitung, atau Auto dari tabel), feedback gaya lari, pembanding di lane 2, slow-motion 0,1–1× |
| Pace Simulator | 400 m – 5 km dengan pace tetap (start melayang), split per 400 m, waktu dibandingkan dengan rumus |
| Training Mode | 13 metode (Easy, Recovery, Long, Strides, Repetition, Tempo, Cruise, Interval VO2max, Billat 30-30, Yasso, Pyramid, Fartlek, Progression) dengan penjelasan, cara benar, kesalahan umum, dan sumber; pace dari profil (VDOT Daniels); hasil per rep + HR rata-rata |
| Profil Pelari | Umur, berat, HR istirahat, PR 5K → VDOT, HRmax, zona HR, pace E/M/T/I/R, prediksi lomba. Detail rumus & sumber: [Notes/TRAINING.md](Notes/TRAINING.md) |
| Race Strategy vs AI | 1600/3000/5000 m melawan 1–3 AI (FSM Pacing/Drafting/Overtake/Kick/Fatigued) dengan model stamina |

Form animasi lari mengikuti riset biomekanika & running economy: [Notes/BIOMEKANIKA.md](Notes/BIOMEKANIKA.md). Form Visualizer juga **mengecek form tiap kaki menapak** (sudut tulang kering & lutut diukur dari tulang animasi, dibanding acuan riset). Hasil lari menampilkan **grafik** detak jantung, laktat, dan split per 400 m.

**Fitur bonus (ketentuan FP, +10%):**

| Bonus | Implementasi |
|---|---|
| Rigging karakter lengkap | Rig humanoid 55 tulang (badan MakeHuman CC0 + outfit sendiri), weight paint, avatar Humanoid Unity ([Notes/RUNNER.md](Notes/RUNNER.md)) |
| Procedural animation / modeling | Semua animasi lari dibuat skrip: IK kaki analitik, lintasan pinggul balistik, puntiran badan, ayun lengan ([SK_Runner_Anim.py](Blender/scripts/SK_Runner_Anim.py)); aset lingkungan dibuat skrip Blender |
| AI sederhana | Pelari lawan FSM (Pacing/Drafting/Overtake/Kick/Fatigued) + model stamina |
| Physics simulation | Bendera finish dengan **Unity Cloth** (gravitasi + angin + hembusan), confetti dengan gravitasi, hambatan udara, dan tumbukan lantai ([Notes/EFEK.md](Notes/EFEK.md)) |
| Particle system | Debu tiap kaki menapak (sinkron fase animasi) dan confetti saat finish |

Efek suara (langkah sinkron cadence, riuh penonton, peluit start) disintesis procedural saat runtime: tanpa file audio pihak ketiga.

Kontrol: bar kamera di bawah layar atau **C** (belakang, samping, depan, orbit, mata pelari, drone, atas, siaran TV, stadion), **Esc** pause, saat race **↑/↓** pace ±5 s/km dan **Spasi** sprint akhir. Tombol 1–20× mempercepat waktu (Pace Simulator/Training).

Sudah dicek: 400 m @ 4:00/km = 96,000 s (Pace Simulator); rep 400 m dari diam = 97,2 s (96 s + akselerasi); race 1600 m 4 pelari selesai dengan selisih ±7 s; build Linux jalan tanpa exception; build WebGL tampil normal di Chrome.

## Tangkapan layar

| | |
|---|---|
| ![Menu utama](Docs/img/unity_menu.png) Menu utama | ![Pace Simulator](Docs/img/unity_pace_sim.png) Pace Simulator + panel jam lari (HR, zona, laktat, VO2, GCT) |
| ![Form Visualizer serong depan](Docs/img/unity_form_oblique.png) Form Visualizer, kamera serong depan | ![Form Visualizer kaki](Docs/img/unity_form_feet.png) Form Visualizer, kamera kaki (cek overstride) |
| ![Training Mode](Docs/img/unity_training_menu.png) Training Mode: 13 metode bersumber | ![Training HUD](Docs/img/unity_training_hud.png) Latihan interval berjalan |
| ![Hasil latihan](Docs/img/unity_training_result.png) Hasil latihan + fisiologi | ![Stadion](Docs/img/unity_overview.png) Stadion 400 m |
| ![Race vs AI](Docs/img/unity_race.png) Race vs 3 AI, kamera siaran TV | ![Grafik hasil](Docs/img/unity_result_charts.png) Grafik HR, laktat, dan split |
| ![Confetti dan bendera](Docs/img/unity_confetti_flag.png) Confetti (particle + physics) dan bendera kain (Cloth) | ![Karakter](Docs/img/blender_runner_rig.png) Karakter: tekstur, wireframe, rig |

Aset 3D buatan sendiri (render Blender):

![Aset Blender](Docs/img/blender_assets.png)

Gaya lari dari samping (Walk, SlowJog, Jog, Run, Sprint):

![Lima gaya lari](Docs/img/runner_unity.png)

## Struktur

```
PaceLab3D/   Project Unity (6000.6.0f1, URP)
Blender/     File .blend sumber model & animasi
Docs/        Screenshot & gambar dokumentasi
Notes/       Catatan teknis (plan, animasi, biomekanika, efek, training)
ppt/         PPT presentasi final (+ PDF)
```

## Setup untuk anggota tim

1. Install **Unity 6000.6.0f1** (versi harus sama persis) lewat Unity Hub, dengan modul *WebGL Build Support* + *Windows Build Support (Mono)*.
2. Install **Blender 5.3**.
3. Install **Git LFS**, lalu jalankan sekali: `git lfs install`
4. Clone repo, lalu buka folder `PaceLab3D/` dari Unity Hub (*Add project from disk*).

## Aturan kerja

- Satu scene hanya diedit satu orang dalam satu waktu. Bagian lain dikerjakan lewat prefab.
- Export model dari Blender ke `PaceLab3D/Assets/_Project/Art/Models/` (`.fbx`, 1 unit = 1 m, Apply Transform).
- Penamaan aset: `SM_` static mesh, `SK_` skeletal mesh, `A_` animasi, `M_` material, `T_` tekstur.
- Branch per fitur (`feat/interval-mode`), merge ke `main` via Pull Request.

## Package utama

URP, Input System, UI Toolkit (UI dibangun dari kode + `PaceLab.uss`), Unity Pipeline (MCP). Lintasan memakai rumus oval analitik (`TrackPath.cs`), bukan Splines, supaya jarak lane 1 tepat 400 m.
