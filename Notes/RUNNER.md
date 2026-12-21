# SK_Runner — Karakter Pelari

Karakter utama PaceLab 3D: pelari bergaya "kalcer", ber-rig lengkap, siap Unity Humanoid.

![Hasil akhir](../Docs/img/runner_final.png)

## Sumber & lisensi

| Bagian | Sumber | Catatan |
|---|---|---|
| Badan, wajah, tangan, tekstur kulit, mata | **MakeHuman / MPFB 2.0.18** (ekstensi Blender) + paket `makehuman_system_assets` | Hasil ekspor berlisensi **CC0**. Ini **bukan hasil pemodelan sendiri** |
| Rig (62 bone, jari lengkap) + weight badan | MPFB, preset `mixamo_unity` | Nama bone `mixamorig:*`, cocok dengan animasi Mixamo |
| Kaos, celana, kaos kaki | Dibuat script (`Blender/scripts/SK_Runner.py`) dari permukaan badan: digeser keluar, dihaluskan, dipotong bidang, diberi tebal | Weight ikut dari badan |
| Sepatu, topi, kacamata, jam | Dimodelkan procedural di script yang sama, ukurannya menyesuaikan kaki/kepala/pergelangan | Buatan sendiri |

Outfit terinspirasi produk nyata (Adidas Adizero Evo SL, Satisfy MothTech muscle tee, Garmin Forerunner 965) tanpa logo atau teks merek.

> **Untuk penilaian:** karena badannya dari MakeHuman, karakter ini sebaiknya **tidak dihitung** sebagai "objek 3D hasil pemodelan sendiri". Syarat minimal 3 objek tetap terpenuhi oleh lintasan, tribun, dan props lain. Cantumkan MakeHuman/MPFB di daftar pustaka. Kalau dosen mewajibkan karakter buatan sendiri, versi procedural lama masih ada di `Blender/scripts/archive/SK_Runner_procedural.py`.

## Sepatu

Dimodel mengikuti foto referensi dari pemilik project (`Docs/img/ref_adizero_evo_sl.png`): upper dan midsole hitam, tiga strip putih besar miring yang turun sampai ke midsole, tali, lidah, kerah berbantalan, dan label kecil di tumit. Bentuk upper dihitung dari ukuran kaki supaya kaki tidak tembus.

![Sepatu](../Docs/img/runner_sepatu.png)

## Perbandingan dengan versi lama

![Lama (kiri) vs baru (kanan)](../Docs/img/runner_perbandingan.png)

| | Versi lama (procedural penuh) | Versi baru (MakeHuman + outfit procedural) |
|---|---|---|
| Tinggi total | 1,76 m | 1,76 m |
| Tinggi kepala (dagu–ubun-ubun) | 0,237 m | 0,236 m |
| Lebar bahu (antar sendi) | 0,396 m | 0,390 m |
| Lengan (bahu–pergelangan) | **0,540 m** | 0,469 m |
| Tungkai (pinggul–pergelangan kaki) | 0,810 m | 0,842 m |
| Bentuk badan | Tabung di-loft, tanpa otot/sendi | Anatomi manusia (otot, lutut, tangan berjari, wajah) |
| Wajah | Polos + hidung/telinga bulat | Wajah lengkap + mata |
| Kulit | Warna polos | Tekstur 2048² (di-tint sawo matang) |
| Rig | Tidak ada | 62 bone, weight lengkap, lolos Unity Humanoid |
| Segitiga | 16,7k | 37,9k |

Masalah utama versi lama: lengan terlalu panjang (±15%), tungkai terlalu pendek, dan badan tanpa bentuk anatomi.

## Isi file

`Blender/SK_Runner.blend` dan `Blender/export/SK_Runner.fbx` berisi armature `SK_Runner` dengan 10 mesh ter-skin:

| Mesh | Segitiga | Di-skin ke |
|---|---|---|
| `Runner_Body` (kulit + rambut) | 18,9k | seluruh rig |
| `Runner_Shirt` | 7,2k | spine, bahu, lengan atas |
| `Runner_Shorts` | 2,5k | hips, paha |
| `Runner_Socks` | 1,1k | betis, kaki |
| `Runner_Shoe_L` / `_R` | 2,9k + 2,9k | Foot + ToeBase (menekuk di pangkal jari) |
| `Runner_Cap`, `Runner_Glasses` | 1,2k + 0,5k | Head |
| `Runner_Watch` | 0,5k | LeftForeArm |
| `Runner_Eyes` | 0,2k | Head / Eye |

Karena aksesori berupa mesh terpisah, pelari AI bisa dibedakan dengan menyembunyikan topi/kacamata atau mengganti warna `M_Shirt`.

Tekstur: `Blender/export/textures/T_Runner_Skin.png`, `T_Runner_Eye.png`.

## Uji yang sudah dilakukan

- **Deformasi rig:** pose lari kasar di Blender, pakaian dan sepatu ikut bergerak tanpa tembus yang terlihat.

  ![Uji pose](../Docs/img/runner_uji_pose.png)
- **Unity 6000.6.0f1:** FBX diimpor sebagai **Humanoid**, avatar valid, 55 bone terpetakan, skala 1, 10 SkinnedMeshRenderer. Di play mode keempat gaya (Idle/Jog/Run/Sprint) berjalan dengan kaki menapak tanah.

## Animasi

Dibuat procedural oleh `Blender/scripts/SK_Runner_Anim.py` (bonus *procedural animation*): tiap gaya = satu siklus 2 langkah yang loop, dibangun dari kurva sudut sendi per fase (pinggul, lutut, pergelangan kaki, ayunan lengan, siku, rotasi panggul, condong badan). Kaki otomatis menapak tanah, dan gaya lari punya fase melayang. Semua animasi in-place; perpindahan diatur script Unity.

| Clip | Frame (30 fps) | Durasi | Cadence dasar | Kecepatan di blend tree |
|---|---|---|---|---|
| Idle | 72 | 2,40 s | – | 0 m/s |
| Walk | 32 | 1,07 s | 112 spm | 1,4 m/s |
| Jog | 22 | 0,73 s | 164 spm | 2,78 m/s (6:00/km) |
| Run | 20 | 0,67 s | 176 spm | 4,0 m/s (4:10/km) |
| Sprint | 18 | 0,60 s | 196 spm | 6,5 m/s (2:34/km) |

![Run](../Docs/img/runner_anim_run.png)

## Di Unity

- Model: `Assets/_Project/Art/Models/Runner/SK_Runner.fbx` (Humanoid, 5 clip loop, material URP Lit otomatis, tekstur di `textures/`).
- Animator: `Assets/_Project/Animator/AC_Runner.controller`, satu state `Locomotion` berisi blend tree 1D dengan parameter:
  - `Speed` (m/s): memilih campuran Idle → Walk → Jog → Run → Sprint.
  - `AnimSpeed`: pengali kecepatan putar. Untuk cadence tertentu: `AnimSpeed = cadence_target / cadence_dasar` (cadence dasar diinterpolasi dari tabel di atas).
- Prefab: `Assets/_Project/Prefabs/Runner.prefab` (Animator terpasang, root motion mati).

![Unity: Idle, Jog, Run, Sprint](../Docs/img/runner_unity.png)

## Yang belum

- Rambut hanya berupa warna gelap di kulit kepala (tertutup topi). Tidak ada alis.
- Tidak ada logo/tulisan merek dan tampilan layar jam (butuh tekstur).
- Animasi procedural: tidak ada gerak jari kaki dan pergelangan tangan. Untuk kualitas lebih, bisa diganti clip Mixamo (rig sudah kompatibel).

## Membangun ulang

1. Pasang ekstensi **MPFB** di Blender (Preferences → Get Extensions → "MPFB").
2. Unduh `makehuman_system_assets_cc0.zip` dari files.makehumancommunity.org dan ekstrak ke folder data pengguna MPFB.
3. Jalankan dari root project (urutan penting, script kedua menambah animasi ke file yang sama):
   ```
   blender -b --python "Blender/scripts/SK_Runner.py"
   blender -b --factory-startup --python "Blender/scripts/SK_Runner_Anim.py"
   ```
4. Salin `Blender/export/SK_Runner.fbx` (+ `textures/`) ke `PaceLab3D/Assets/_Project/Art/Models/Runner/`.
   Semua ukuran (proporsi badan, warna, panjang kaos, bentuk sepatu) ada di bagian parameter di awal script.
