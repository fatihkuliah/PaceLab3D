# ASSETS — Rencana Aset 3D PaceLab 3D

> Daftar lengkap aset 3D, spesifikasi, metode pembuatan, dan aturan export.
> Terkait: [PLAN.md](PLAN.md) §5.

---

## 1. Metode Pembuatan

Syarat tugas: objek 3D harus **hasil pemodelan sendiri**. Karena itu:

| Metode | Dipakai? | Alasan |
|---|---|---|
| **Script Python Blender (procedural)**, dibuat via MCP | ✅ Utama untuk environment & props | Model dibangun dari geometri sendiri, ukurannya presisi (lintasan harus tepat 400 m), bisa diulang, dan scriptnya masuk repo. Bisa diklaim sebagai **bonus procedural modeling** |
| **Modeling manual di Blender** | ✅ Wajib untuk karakter + polish | Ada proses yang bisa didokumentasikan di PPT (screenshot, timelapse). Karakter & rigging paling aman dikerjakan tangan |
| Generator AI (`generate_3d`: Tripo, Meshy, dll.) | ❌ | Bukan hasil pemodelan sendiri |
| Asset store / Sketchfab / Poly Haven model | ❌ untuk objek yang dinilai | Boleh hanya untuk HDRI/skybox atau tekstur, dengan sumber dicantumkan |
| Mixamo | ⚠️ hanya referensi | Animasi buatan sendiri lebih aman untuk bonus rigging |

**Alur kerja procedural:**
1. Script disimpan di `Blender/scripts/<nama_aset>.py` (1 file per aset, parameter ukuran di bagian atas).
2. Script dijalankan di Blender → hasilnya disimpan sebagai `Blender/<nama_aset>.blend`.
3. Anggota tim merapikan atau menambah detail secara manual bila perlu, sambil merekam screenshot untuk PPT.
4. Export `.fbx` ke `PaceLab3D/Assets/_Project/Art/Models/`.

---

## 2. Konvensi

| Item | Aturan |
|---|---|
| Satuan | 1 Blender unit = **1 meter**, Scene → Units: Metric, scale 1.0 |
| Orientasi | Lintasan: sumbu panjang = **X**, lebar = Y (Blender) → Unity X/Z |
| Origin | Lintasan: tengah lapangan di (0,0,0). Props: di **dasar** objek (menapak tanah) |
| Penamaan objek | `SM_` static mesh, `SK_` skeletal mesh, `A_` animasi, `M_` material, `T_` tekstur |
| File | `Blender/SM_Track.blend`, `Blender/SK_Runner.blend`, dst. |
| Transform | **Apply All Transforms** sebelum export (scale 1, rotation 0) |
| Normal | Shade Auto Smooth (30°), cek face orientation (tidak ada biru → merah terbalik) |
| UV | Semua mesh yang bertekstur wajib di-unwrap, tidak overlap (kecuali tiling) |

**Budget performa (target WebGL):**
| Kategori | Batas segitiga |
|---|---|
| Seluruh scene | < 300k tris |
| Karakter pelari (termasuk outfit & aksesori) | ≤ 40k tris |
| Segmen tribun | ≤ 5k tris |
| Prop kecil | ≤ 1k tris |
| Tekstur | ≤ 2048², umumnya 1024² |

---

## 3. Daftar Aset

Prioritas: **P1** = wajib (syarat minimal), **P2** = penting, **P3** = jika sempat.
PIC: **A** = Environment, **B** = Karakter, **C** = Programmer.

### 3.1 Ringkasan

| # | Aset | Prio | Metode | PIC | Dipakai di |
|---|---|---|---|---|---|
| 1 | `SM_Track`: lintasan 400 m + infield | P1 | Procedural | A | Semua mode |
| 2 | `SK_Runner`: karakter pelari (rigged) — detail di [RUNNER.md](RUNNER.md) | P1 | Badan MakeHuman (CC0) + outfit procedural | B | Semua mode |
| 3 | `SM_Grandstand`: tribun modular | P1 | Procedural + manual detail | A | Semua mode |
| 4 | `SM_FinishGantry`: gawang start/finish + jam | P2 | Procedural | A | Pace Sim, Interval, Race |
| 5 | `SM_Cone`: cone / marker | P2 | Procedural | A | Interval, Form Visualizer |
| 6 | `SM_DistanceMarker`: papan jarak 100 m | P2 | Procedural | A | Semua mode |
| 7 | `SM_Scoreboard`: papan skor besar | P2 | Procedural | A | Race |
| 8 | `SM_Bench`: bangku pemain | P3 | Procedural | A | Dekorasi |
| 9 | `SM_LightTower`: tiang lampu stadion | P3 | Procedural | A | Dekorasi |
| 10 | `SM_Fence`: pagar pembatas | P3 | Procedural | A | Dekorasi |
| 11 | `SM_Flag`: bendera / banner | P3 | Procedural (+ Cloth sim) | A | Dekorasi, bonus physics |
| 12 | `SM_Footprint`: decal jejak kaki | P3 | Procedural (plane) | C | Form Visualizer |

**Minimal untuk lolos syarat (≥ 3 objek buatan sendiri):** #1, #3, dan satu prop lain (mis. #4). Badan karakter #2 berasal dari MakeHuman, jadi tidak dihitung sebagai buatan sendiri (outfit & aksesorinya buatan sendiri).

---

### 3.2 Detail Aset

#### #1 `SM_Track`: Lintasan Atletik 400 m — P1
**Ukuran (standar World Athletics):**
| Parameter | Nilai |
|---|---|
| Panjang lurus | 84,39 m (×2) |
| Radius tikungan (tepi dalam / kerb) | 36,50 m |
| Jumlah lane | 8 |
| Lebar lane | 1,22 m (termasuk garis 5 cm) |
| Lebar total lintasan | 9,76 m |
| Garis lari lane 1 | 0,30 m dari kerb → keliling tepat 400 m |
| Ukuran luar oval | ±176,9 m × 92,5 m |
| Area aman luar | +2 m di sekeliling (tartan polos) |

**Komponen mesh (dipisah per material):**
- `Track_Surface`: permukaan tartan 8 lane (+ run-off)
- `Track_Lines`: garis lane putih (strip tipis 5 cm, sedikit di atas permukaan +2 mm untuk hindari z-fighting) **atau** dari tekstur
- `Track_Kerb`: kerb dalam (balok 5 cm × 5 cm, putih/aluminium)
- `Infield_Grass`: rumput di dalam oval
- `Ground_Outer`: tanah/beton di luar lintasan sampai tribun
- `Track_StartFinish`: garis start/finish (putih tebal) + garis start bertingkat (stagger) per lane — P2
- Penanda lane (angka 1–8 di garis start): P3, bisa pakai decal/tekstur

**Material:** `M_Tartan` (merah bata, roughness tinggi, normal map butiran halus), `M_LineWhite`, `M_Grass` (tiling + sedikit variasi warna), `M_Concrete`.

**Catatan teknis:**
- Tikungan dibuat dengan segmen cukup halus (≥ 64 segmen per setengah lingkaran) supaya tidak terlihat bersudut.
- UV lintasan: U mengikuti arah lari (panjang), V melintang. Tekstur tartan bisa tiling.
- **Data jalur lane 1 juga diekspor** (atau dibangun ulang di Unity dengan rumus yang sama) untuk `TrackPath` spline. Harus identik.

#### #2 `SK_Runner`: Karakter Pelari — P1
| Parameter | Nilai |
|---|---|
| Tinggi | 1,75 m |
| Gaya | Low-poly stylized (tidak perlu realistis), proporsi atletis |
| Poly | ≤ 40k tris (saat ini ±37,9k) |
| Outfit | Gaya "pelari kalcer": muscle tee berlubang, split shorts, kaos kaki crew, sepatu 3 strip, topi lari, kacamata sport, jam GPS. Terinspirasi produk nyata, tanpa logo/teks merek |
| Pose rig | T-pose atau A-pose, menghadap −Y (Blender) |
| Material | `M_Skin`, `M_Shirt` (warna bisa diganti di Unity untuk pelari AI), `M_Shorts`, `M_Shoes` |
| UV | 1 atlas 1024² (atau warna per material tanpa tekstur) |

**Rigging (bonus rigging lengkap):**
- Pakai **Rigify** (Human meta-rig) atau armature manual.
- Bone minimal agar cocok dengan **Unity Humanoid**: Hips, Spine, Chest, UpperChest (opsional), Neck, Head, Shoulder L/R, UpperArm L/R, LowerArm L/R, Hand L/R, UpperLeg L/R, LowerLeg L/R, Foot L/R, Toes L/R.
- Jari opsional (nilai tambah "rigging lengkap"): minimal 3 bone per jari, atau mitten.
- Weight painting rapi di bahu, siku, lutut, dan pinggul (area yang paling bergerak saat lari).
- Rigify: export hanya bone **DEF-** (deform) atau gunakan add-on "Rigify to Unity". Kalau tidak, hierarki tulang di Unity jadi berantakan.

**Animasi** (30 fps, loop mulus, **in-place**/tanpa root motion, 1 clip = 1 siklus = 2 langkah):
| Clip | Pace acuan | Durasi siklus | Ciri gerakan |
|---|---|---|---|
| `A_Runner_Idle` | — | 2–3 s | Bernapas, sedikit goyang |
| `A_Runner_Walk` | ~10:00/km | ~1,0 s | Jalan recovery |
| `A_Runner_Jog` | ~7:00/km | ~0,74 s | Langkah pendek, lutut rendah, tangan santai, badan tegak |
| `A_Runner_Run` | ~5:00/km | ~0,70 s | Langkah sedang, ayunan tangan aktif |
| `A_Runner_Sprint` | ~3:00/km | ~0,63 s | Lutut tinggi, tumit ke bokong, condong ke depan, ayunan tangan besar |
| `A_Runner_Finish` | — | 1–2 s | P3: angkat tangan / berhenti |

> Durasi siklus = 120 / cadence. Di Unity, kecepatan playback diatur ulang sesuai cadence input, jadi durasi asli clip cukup pendekatan.
> Pose kunci per siklus: contact → down → passing → up → flight (×2 sisi). Pakai video slow-motion pelari dari samping sebagai referensi.

#### #3 `SM_Grandstand`: Tribun Modular — P1
| Parameter | Nilai |
|---|---|
| Modul | 1 segmen lebar 10 m, 8 baris tempat duduk |
| Baris | tinggi anak tangga 0,4 m, kedalaman 0,8 m |
| Komponen | Struktur beton bertingkat, kursi (instance), pagar depan, tangga akses, atap P3 |
| Penempatan | Diduplikasi sepanjang 1 atau 2 sisi lurus (8–9 segmen per sisi) |
| Poly | ≤ 5k tris per segmen (kursi pakai bentuk sederhana) |
| Material | `M_Concrete`, `M_SeatBlue` / warna tim, `M_Metal` |

Penonton (P3): billboard / silhouette sederhana atau kapsul berwarna. Jangan pakai model detail.

#### #4 `SM_FinishGantry`: Gawang Start/Finish — P2
- Rangka melengkung / portal di atas garis finish, bentang ±11 m (seluruh lebar lintasan + tepi), tinggi 4 m.
- Panel di atas untuk tulisan "FINISH" (tekstur) dan **jam digital** (area kosong, angka dari UI world-space di Unity).
- Material: `M_Metal`, `M_BannerPrint`.

#### #5 `SM_Cone`: Cone — P2
- Tinggi 0,3 m, alas 0,2 m persegi. Oranye + strip putih.
- Dipakai sebagai penanda jarak interval (start rep / akhir recovery), dan dipindah posisinya oleh script.

#### #6 `SM_DistanceMarker`: Papan Jarak — P2
- Papan kecil di tepi dalam setiap 100 m (0, 100, 200, 300). Tinggi 0,6 m.
- Angka via tekstur (4 variasi) atau satu mesh + teks dari Unity.

#### #7 `SM_Scoreboard`: Papan Skor — P2
- Layar besar di luar tikungan, 8 m × 4 m, di atas tiang.
- Bagian layar = material emissive/hitam. Isinya ditampilkan oleh UI world-space atau RenderTexture (posisi live race).

#### #8–#11 Dekorasi — P3
| Aset | Spesifikasi singkat |
|---|---|
| `SM_Bench` | Bangku 2 m, rangka besi + dudukan kayu/plastik. Di sisi lapangan |
| `SM_LightTower` | Tiang 25 m + panel lampu (emissive). 4 buah di sudut. Bisa jadi sumber light di mode malam (P3) |
| `SM_Fence` | Modul 2,5 m, pagar rendah 1 m antara lintasan dan tribun |
| `SM_Flag` | Tiang + kain (plane bersubdivisi). Bergerak dengan Unity **Cloth** = bonus physics |

#### #12 `SM_Footprint`: Jejak Kaki — P3
- Plane 0,3 m × 0,12 m dengan tekstur jejak sepatu (alpha). Di-spawn script setiap kontak kaki di Form Visualizer untuk memperlihatkan panjang langkah.

---

## 4. Material & Tekstur

| Material | Warna dasar | Tekstur | Sumber |
|---|---|---|---|
| `M_Tartan` | #B0413E (merah bata) | Noise butiran → normal/roughness | Procedural Blender, di-bake ke 1024² |
| `M_LineWhite` | #F2F2F2 | — | Warna polos |
| `M_Grass` | #4C7A2E | Noise variasi + strip potong rumput (P3) | Procedural, bake |
| `M_Concrete` | #9A9A96 | Noise halus | Procedural, bake |
| `M_SeatBlue` | #2F5DA8 | — | Warna polos |
| `M_Metal` | #C8CCD0, metallic 1 | — | Warna polos |
| `M_Skin` / `M_Shirt` / `M_Shorts` / `M_Shoes` | bebas | Atlas karakter (opsional) | Manual paint / warna polos |
| `M_ConeOrange` | #FF6A13 | — | Warna polos |
| Skybox/HDRI | — | HDRI langit cerah | Poly Haven (CC0, cantumkan di daftar pustaka) |

**Catatan:** node procedural Blender **tidak ikut** ke Unity lewat FBX. Pilihannya: (a) bake ke PNG lalu pasang di material URP, atau (b) cukup warna + parameter di material URP (lebih cepat, cocok untuk warna polos).

---

## 5. Export ke Unity

**Pengaturan FBX (File → Export → FBX):**
| Opsi | Nilai |
|---|---|
| Limit to | Selected Objects (export per aset) |
| Object Types | Mesh (+ Armature untuk karakter) |
| Apply Scalings | FBX All |
| Forward / Up | −Z Forward / Y Up |
| Apply Unit | ✅ |
| Apply Transform | ✅ (eksperimental, cek hasil di Unity) |
| Armature | Add Leaf Bones ❌, Only Deform Bones ✅ |
| Bake Animation | ✅ (karakter), NLA Strips/All Actions sesuai kebutuhan |

**Setelah import di Unity:**
- Model → Scale Factor 1, cek ukuran (kapsul 2 m sebagai pembanding).
- Karakter → Rig: **Humanoid**, Configure Avatar, pastikan semua bone terpetakan.
- Animasi → Loop Time ✅, Loop Pose ✅, Root Transform Rotation/Position Y: Bake Into Pose.
- Materials → Extract Materials ke `Art/Materials`, lalu ganti ke shader URP Lit.

---

## 6. Urutan Pengerjaan

| Minggu | Aset | Output |
|---|---|---|
| 1 | `SM_Track` blockout (ukuran presisi, tanpa tekstur) | Lintasan cocok dengan spline Unity, 400 m terverifikasi |
| 1–2 | `SK_Runner` modeling | Mesh final + UV |
| 2 | `SM_Track` final + material, `SM_Grandstand` | Scene utama sudah terlihat seperti stadion |
| 2–3 | `SK_Runner` rigging + 5 animasi | Pelari beranimasi di Unity (Blend Tree) |
| 3 | `SM_FinishGantry`, `SM_Cone`, `SM_DistanceMarker` | Props fungsional |
| 4 | `SM_Scoreboard`, variasi warna pelari AI | Mendukung mode Race |
| 5 | Dekorasi P3 (bench, light tower, fence, flag) | Polish |

---

## 7. Dokumentasi untuk PPT (kumpulkan selama proses)

Untuk setiap aset utama (#1, #2, #3):
- [ ] Screenshot referensi
- [ ] Screenshot blockout / tahap awal
- [ ] Screenshot wireframe + jumlah tris
- [ ] Screenshot UV layout
- [ ] Render hasil akhir (material)
- [ ] Potongan script procedural (untuk aset procedural) → slide bonus procedural modeling

Karakter tambahan:
- [ ] Screenshot rig (pose mode) + weight paint
- [ ] Pose kunci siklus lari (contact, passing, flight)
- [ ] GIF/clip animasi jog vs sprint berdampingan

---

## 8. Checklist Status

| Aset | Blockout | Model final | UV | Material | Rig/Anim | Export | Di Unity |
|---|---|---|---|---|---|---|---|
| SM_Track | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SK_Runner | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| SM_Grandstand | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_FinishGantry | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_Cone | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_DistanceMarker | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_Scoreboard | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_Bench | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_LightTower | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_Fence | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_Flag | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
| SM_Footprint | ☐ | ☐ | ☐ | ☐ | — | ☐ | ☐ |
