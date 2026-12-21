# PaceLab 3D: Running Track Simulator

Final Project **Permodelan 3D**. Aplikasi interaktif 3D (Unity) untuk simulasi latihan lari di lintasan atletik 400 m: visualisasi gaya lari (pace / cadence / panjang langkah), pace simulator, training mode (13 metode latihan bersumber), dan race strategy melawan AI, lengkap dengan data ala jam lari (HR, zona, laktat, VO2, kalori, TRIMP, running dynamics).

Rencana lengkap: [Notes/PLAN.md](Notes/PLAN.md)

## Menjalankan

Buka scene `Assets/_Project/Scenes/TrackScene.unity`, lalu tekan Play. Scene bisa dibangun ulang dari aset lewat menu **PaceLab > Build Track Scene**. Build Linux: `File > Build Profiles`, output ke `PaceLab3D/Builds/` (tidak di-commit).

| Mode | Isi |
|---|---|
| Form Visualizer | Atur pace / cadence / langkah (2 diatur, 1 dihitung, atau Auto dari tabel), feedback gaya lari, pembanding di lane 2, slow-motion 0,25–1× |
| Pace Simulator | 400 m – 5 km dengan pace tetap (start melayang), split per 400 m, waktu dibandingkan dengan rumus |
| Training Mode | 13 metode (Easy, Recovery, Long, Strides, Repetition, Tempo, Cruise, Interval VO2max, Billat 30-30, Yasso, Pyramid, Fartlek, Progression) dengan penjelasan, cara benar, kesalahan umum, dan sumber; pace dari profil (VDOT Daniels); hasil per rep + HR rata-rata |
| Profil Pelari | Umur, berat, HR istirahat, PR 5K → VDOT, HRmax, zona HR, pace E/M/T/I/R, prediksi lomba. Detail rumus & sumber: [Notes/TRAINING.md](Notes/TRAINING.md) |
| Race Strategy vs AI | 1600/3000/5000 m melawan 1–3 AI (FSM Pacing/Drafting/Overtake/Kick/Fatigued) dengan model stamina |

Form animasi lari mengikuti riset biomekanika & running economy: [Notes/BIOMEKANIKA.md](Notes/BIOMEKANIKA.md).

Kontrol: bar kamera di bawah layar atau **C** (belakang, samping, depan, orbit, mata pelari, drone, atas, siaran TV, stadion), **Esc** pause, saat race **↑/↓** pace ±5 s/km dan **Spasi** sprint akhir. Tombol 1–20× mempercepat waktu (Pace Simulator/Training).

Sudah dicek: 400 m @ 4:00/km = 96,000 s (Pace Simulator); rep 400 m dari diam = 97,2 s (96 s + akselerasi); race 1600 m 4 pelari selesai dengan selisih ±7 s; build Linux jalan tanpa exception.

## Tangkapan layar

| | |
|---|---|
| ![Menu utama](Docs/img/unity_menu.png) Menu utama | ![Pace Simulator](Docs/img/unity_pace_sim.png) Pace Simulator + panel jam lari (HR, zona, laktat, VO2, GCT) |
| ![Form Visualizer serong depan](Docs/img/unity_form_oblique.png) Form Visualizer, kamera serong depan | ![Form Visualizer kaki](Docs/img/unity_form_feet.png) Form Visualizer, kamera kaki (cek overstride) |
| ![Training Mode](Docs/img/unity_training_menu.png) Training Mode: 13 metode bersumber | ![Training HUD](Docs/img/unity_training_hud.png) Latihan interval berjalan |
| ![Hasil latihan](Docs/img/unity_training_result.png) Hasil latihan + fisiologi | ![Stadion](Docs/img/unity_overview.png) Stadion 400 m |

Gaya lari dari samping (Walk, SlowJog, Jog, Run, Sprint):

![Lima gaya lari](Docs/img/runner_unity.png)

## Struktur

```
PaceLab3D/   Project Unity (6000.6.0f1, URP)
Blender/     File .blend sumber model & animasi
Docs/        PPT, laporan, screenshot
Notes/       Catatan & dokumen markdown (plan, dll)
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
