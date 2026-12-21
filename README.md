# PaceLab 3D: Running Track Simulator

Final Project **Permodelan 3D**. Aplikasi interaktif 3D (Unity) untuk simulasi latihan lari di lintasan atletik 400 m: visualisasi gaya lari (pace / cadence / panjang langkah), pace simulator, interval training, dan race strategy melawan AI.

Rencana lengkap: [Notes/PLAN.md](Notes/PLAN.md)

## Menjalankan

Buka scene `Assets/_Project/Scenes/TrackScene.unity`, lalu tekan Play. Scene bisa dibangun ulang dari aset lewat menu **PaceLab > Build Track Scene**. Build Linux: `File > Build Profiles`, output ke `PaceLab3D/Builds/` (tidak di-commit).

| Mode | Isi |
|---|---|
| Form Visualizer | Atur pace / cadence / langkah (2 diatur, 1 dihitung, atau Auto dari tabel), feedback gaya lari, pembanding di lane 2, slow-motion 0,25–1× |
| Pace Simulator | 400 m – 5 km dengan pace tetap (start melayang), split per 400 m, waktu dibandingkan dengan rumus |
| Interval Training | Preset 8×200, 6×400, 5×1000, 4×800 atau custom; fase work/recovery, cone penanda, tabel waktu per rep |
| Race Strategy vs AI | 1600/3000/5000 m melawan 1–3 AI (FSM Pacing/Drafting/Overtake/Kick/Fatigued) dengan model stamina |

Kontrol: **C** ganti kamera (ikut, samping, depan, orbit drag mouse, overview), **Esc** pause, saat race **↑/↓** pace ±5 s/km dan **Spasi** sprint akhir. Tombol 1–10× mempercepat waktu (Pace Simulator/Interval).

Sudah dicek: 400 m @ 4:00/km = 96,000 s (Pace Simulator); rep 400 m dari diam = 97,2 s (96 s + akselerasi); race 1600 m 4 pelari selesai dengan selisih ±7 s; build Linux jalan tanpa exception.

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
