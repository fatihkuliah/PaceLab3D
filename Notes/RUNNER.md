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

Dibuat procedural oleh `Blender/scripts/SK_Runner_Anim.py` (bonus *procedural animation*). Tiap gaya = satu siklus 2 langkah yang loop. Semua in-place; perpindahan diatur script Unity.

**Cara kerja (v2, berbasis form lari yang benar):**
- **Kaki stance pakai IK analitik 2 tulang.** Titik tumpu (tumit, lalu sendi jari saat tumit naik) dikunci di tanah dan bergerak mundur tepat sebesar kecepatan clip, jadi di Unity kaki tidak selip. Telapak berguling tumit → rata → jari (jari tetap rata saat tumit naik).
- **Kaki ayun** memakai kunci sudut dari literatur: heel recovery (lutut menekuk maks) lalu knee drive (paha ke depan), kemudian lutut membuka dan kaki ditarik ke bawah badan sebelum mendarat.
- **Tinggi pinggul**: terendah di tengah stance (redaman lutut), tertinggi di tengah fase melayang. Osilasi vertikal: SlowJog 6,4 cm, Jog 6,7 cm, Run 8 cm, Sprint 6,4 cm, Walk 4,2 cm (pendulum terbalik).
- **Pelvic drop terkontrol**: saat satu kaki menapak, panggul sisi ayun turun 4° (puncak di tengah stance) lalu kembali rata. Badan dan paha dikompensasi tetap tegak, dan IK kaki tumpu memperhitungkan sendi pinggul yang naik. Ini fungsi gluteus medius; lihat [BIOMEKANIKA.md](BIOMEKANIKA.md).
- **Lintasan pinggul berbasis fisika** (perbaikan "keangkat sebelum mendarat"): dulu ada parameter `flight` yang menaikkan pinggul 3–5 cm dalam ±40 ms. Sekarang fase melayang = parabola balistik (g = 9,81) dari toe-off ke kontak, dan fase tumpu = kurva Hermite halus dengan kecepatan vertikal menyambung. Diverifikasi di Unity: perubahan maks 0,57 cm/10 ms, tanpa lonjakan.
- **Running economy**: waktu kontak dipersingkat (Jog 0,40→0,38, Run 0,34→0,30, Sprint 0,25→0,20 duty factor) supaya kaki tidak tertinggal jauh saat toe-off. Lutut maks saat menapak 48–52° (dulu s/d 63°), osilasi vertikal 4,7–6,5 cm.
- **Anti-overstride**: saat mendarat tulang kering hampir tegak, lutut di atas pergelangan kaki. Sudut tibia saat kontak: SlowJog +1,9°, Jog +3,1°, Run +3,0°, Sprint +4,0° (sebelumnya 5,3 / 7,9 / 9,3 / 13,2°). Pelari tanpa keluhan rata-rata ±6,4°, kelompok nyeri SI ±10° ([PMC8989488](https://pmc.ncbi.nlm.nih.gov/articles/PMC8989488/table/tbl_002)); tibia vertikal/fleksi meredam impak lebih baik daripada tibia ekstensi ([Physio-pedia, Souza 2016](https://www.physio-pedia.com/Assessment_of_Running_Biomechanics)); overstriding = rem lebih besar ([Marathon Handbook](https://marathonhandbook.com/overstriding/)). Dicapai dengan lutut lebih menekuk saat kontak dan titik mendarat sedikit mundur. Kalau titik mendarat saja yang dimundurkan, pinggul turun terlalu dalam saat toe-off dan osilasi vertikal naik ke 15–25 cm. Jalan kaki tetap mendarat dengan tumit (tibia +17,6°, normal untuk jalan).
- **Lebar langkah**: jarak antar pergelangan kaki ±11,4 cm di semua gaya (sebelumnya 27,6 cm, lebih lebar dari panggul 21 cm, jadi terlihat ngangkang). Saat lari, kaki mendarat dekat garis tengah badan (lebar langkah mendekati nol; [Arellano & Kram 2011](https://grants.hhp.uh.edu/arellano/docs/J%20Biomech%202011%20Arellano.pdf)), tapi tidak menyilang (crossover gait menaikkan strain IT band >20%; [iRunFar](https://irunfar.com/going-wide-the-role-of-stride-width-in-running-injury-and-economy), [RunnersConnect](https://runnersconnect.net/running-injury-prevention/stride-width-injuries/)). Telapak diputar balik agar tetap rata. Pose Idle selebar panggul (20 cm).
- **Badan**: condong ke depan dari pergelangan kaki (5–10°), punggung lurus, kepala tetap memandang lurus. Panggul berputar mengikuti kaki ayun, dada berlawanan.
- **Lengan**: berayun dari bahu, berlawanan dengan kaki. Siku ±90°, lebih menekuk saat di depan (tangan ke dada) dan terbuka di belakang (tangan lewat pinggang). Ayunan depan-belakang tanpa menyilang garis tengah, kepalan longgar.

**Acuan form:**

| Aspek | Acuan | Di animasi (Run 4 m/s) |
|---|---|---|
| Posisi mendarat | dekat di bawah badan, bukan jauh di depan (anti-overstriding) | pergelangan kaki 0,30 m di depan pinggul |
| Lutut saat kontak / tengah stance | ±20° / ±40° | 20° / ±40° |
| Lutut maks saat ayun | 90° (jog) – 125° (lari cepat) | Jog 96°, Run 112°, Sprint 128° |
| Pinggul maks saat ayun | ±45–55° | Run 50°, Sprint 72° |
| Lengan | siku ±90°, ayun dari bahu | siku 76–114° fleksi |

Sumber: [Physio-pedia: Running Biomechanics](https://www.physio-pedia.com/Running_Biomechanics), [Outside: The Basics of Arm Form for Runners](https://run.outsideonline.com/training/getting-started/the-basics-of-arm-form-for-runners/), [Peloton: Running form](https://www.onepeloton.com/en-GB/blog/running-form).

**Cek otomatis** (dicetak saat script jalan, gagal bila > 10 mm): titik tumpu dari tanah maks 0,2 mm (Jog/Run), 2,4 mm (Walk), 6,6 mm (Sprint); selip ≤ 4,2 mm; tidak ada titik yang menembus tanah lebih dari 6,6 mm.

| Clip | Frame (30 fps) | Durasi | Cadence dasar | Kecepatan di blend tree |
|---|---|---|---|---|
| Idle | 72 | 2,40 s | – | 0 m/s |
| Walk | 32 | 1,07 s | 112 spm | 1,4 m/s |
| SlowJog | 22 | 0,73 s | 160 spm | 1,8 m/s (9:16/km) |
| Jog | 22 | 0,73 s | 164 spm | 2,78 m/s (6:00/km) |
| Run | 20 | 0,67 s | 176 spm | 4,0 m/s (4:10/km) |
| Sprint | 18 | 0,60 s | 196 spm | 6,5 m/s (2:34/km) |

![Run](../Docs/img/runner_anim_run.png)

## Di Unity

- Model: `Assets/_Project/Art/Models/Runner/SK_Runner.fbx` (Humanoid, 5 clip loop, material URP Lit otomatis, tekstur di `textures/`).
- Animator: `Assets/_Project/Animator/AC_Runner.controller`, satu state `Locomotion` berisi blend tree 1D dengan parameter:
  - `Speed` (m/s): memilih campuran Idle@0 → Walk@1,4 → Walk@1,6 → SlowJog@1,8 → Jog@2,78 → Run@4 → Sprint@6,5. Walk dipasang dua kali supaya campuran jalan + lari (yang terlihat kaku) hanya di 1,6–1,8 m/s, mirip transisi jalan→lari manusia (±2 m/s). Pace 7:30–9:15/km memakai campuran SlowJog–Jog (sama-sama lari).
  - `AnimSpeed`: pengali kecepatan putar. Untuk cadence tertentu: `AnimSpeed = cadence_target / cadence_dasar` (cadence dasar diinterpolasi dari tabel di atas).
- Prefab: `Assets/_Project/Prefabs/Runner.prefab` (Animator terpasang, root motion mati).

![Unity: Idle, Jog, Run, Sprint](../Docs/img/runner_unity.png)

## Yang belum

- Rambut hanya berupa warna gelap di kulit kepala (tertutup topi). Tidak ada alis.
- Tidak ada logo/tulisan merek dan tampilan layar jam (butuh tekstur).
- Animasi procedural: pergelangan tangan dan jari tangan statis, panggul tidak turun ke samping (pelvic drop). Untuk kualitas lebih, bisa diganti clip motion capture/Mixamo (rig sudah kompatibel).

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
