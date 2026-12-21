# PaceLab 3D: Running Track Simulator

Final Project **Permodelan 3D**. Aplikasi interaktif 3D (Unity) untuk simulasi latihan lari di lintasan atletik 400 m: visualisasi gaya lari (pace / cadence / panjang langkah), pace simulator, interval training, dan race strategy melawan AI.

Rencana lengkap: [Notes/PLAN.md](Notes/PLAN.md)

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

URP, Splines, Animation Rigging, Cinemachine, Input System, TextMeshPro/uGUI, Unity Pipeline (MCP).
