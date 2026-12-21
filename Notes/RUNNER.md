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

**Cara kerja (v3, berbasis biomekanika & running economy; riset lengkap di [BIOMEKANIKA.md](BIOMEKANIKA.md)):**
- **Kaki tumpu: IK analitik 2 tulang.** Titik tumpu (tumit, lalu sendi jari saat tumit naik) dikunci di tanah dan bergerak mundur tepat sebesar kecepatan klip, jadi di Unity kaki tidak selip. Telapak berguling tumit → rata → jari (jari tetap rata saat tumit naik).
- **Kaki ayun:** kunci sudut dari literatur. Urutannya heel recovery (lutut menekuk maks), knee drive (paha ke depan), lalu tungkai bawah ditarik balik ke bawah badan sebelum mendarat.
- **Lintasan pinggul berbasis fisika.** Fase tumpu = kurva Hermite halus: dari tinggi kontak turun ke titik terendah di 45% tumpu (kaki meredam seperti pegas, `drop`), lalu naik ke toe-off. Fase melayang = parabola balistik (g = 9,81 m/s²) dari toe-off ke kontak berikutnya, dengan kecepatan vertikal yang menyambung. Tinggi toe-off dibatasi ≤ tinggi kontak (langkah simetris). Ini menggantikan parameter `flight` lama yang menaikkan pinggul 3–5 cm dalam ±40 ms ("keangkat" sebelum mendarat). Di Unity perubahan maksnya 0,57 cm per 10 ms.
- **Anti-overstride:** tulang kering hampir tegak saat kontak (lutut di atas pergelangan), dicapai lewat tekukan lutut kontak + titik mendarat (`land`) + waktu kontak yang lebih singkat.
- **Pelvic drop terkontrol (gluteus medius):** saat satu kaki menapak, panggul sisi ayun turun maks `CPD` = 4° (puncak di tengah tumpu), lalu rata lagi saat melayang. Badan & paha dikompensasi tetap tegak, dan IK kaki tumpu memperhitungkan sendi pinggul yang naik `half_w·sin(drop)`.
- **Lebar langkah:** paha dirapatkan `ADDUCT` = 9° (rest MakeHuman kakinya terbuka) dan telapak diputar balik agar tetap rata. Kaki mendarat dekat garis tengah tanpa menyilang.
- **Badan (v4, supaya tidak kaku seperti papan):**
  - Panggul berputar (`yaw` 7–10°) ikut kaki ayun; paha dikompensasi tetap lurus ke depan.
  - Tulang belakang berputar berlawanan panggul sebesar `TWIST` = 2,4× (dibagi Spine/Spine1/Spine2 = 20/35/45%, terbesar di torakal), jadi garis bahu berputar ±2× panggul. Jalan kaki memakai 1,6×.
  - Bahu (klavikula/skapula) maju-mundur ikut ayunan lengan, maks `SCAP` = 7° (protraksi/retraksi).
  - Condong dari pergelangan kaki (`lean`, Spine 50/30/20%), dan sedikit menekuk saat tumpu (`TRUNK_BOB` = ±30% lean, terdalam di 45% tumpu) lalu tegak lagi saat melayang: 2 osilasi per siklus.
  - Kepala dikompensasi 90%: tetap memandang lurus, tapi masih bergerak sedikit (≤3°) supaya tidak terlihat terkunci.

  | Gerak badan (`measure_trunk.py`) | Acuan | Sebelum | Sekarang |
  |---|---|---|---|
  | Putaran panggul per langkah | 16–21° ([Lang 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10611096/), 3–5,5 m/s) | 10–16° | 14–20° |
  | Putaran garis bahu per langkah | 34–45°, ±2× panggul, berlawanan arah (idem) | 6–10° | 27–43° |
  | Condong badan | ±7° (3,6–10,8°); naik sedikit saat tumpu ([Warrener 2021](https://skeleton.hsites.harvard.edu/publications/effect-trunk-flexion-angle-lower-limb-mechanics-during-running)) | konstan | rata-rata 4–8°, berayun 2–4,6° |
  | Kepala | stabil, pandangan lurus | terkunci 0° | ≤3° |

  Pelari elit menjaga condong badan tetap walau lebih cepat, sedangkan pelari rekreasi makin condong ([Preece 2016](https://salford-repository.worktribe.com/output/1404607/how-do-elite-endurance-runners-alter-movements-of-the-spine-and-pelvis-as-running-speed-increases)). Di animasi condong naik 4→8° dari jog ke sprint, sesuai pola pelari rekreasi.
- **Lengan:** ayun dari bahu berlawanan kaki, puncak depan saat paha lawan paling depan. Siku ±90°: lebih menekuk di depan, terbuka di belakang. Saat di depan, lengan bawah berputar ke dalam maks `ARM_IN` = 24° (tangan 15–18 cm dari garis tengah, sebelumnya 24 cm lurus maju-mundur) dan kembali lurus saat di belakang. Lengan menyeimbangkan putaran badan akibat kaki (Hinrichs 1987), jadi gerak sedikit diagonal itu natural asal tidak menyilang. Kepalan longgar.

**Parameter per gaya** (`GAITS` di `SK_Runner_Anim.py`):

| Gaya | Cadence | Kecepatan | Duty (stance) | land | Lutut kontak / tengah / toe-off | drop | Pitch telapak [(u, °)] | Pinggul ayun maks | Lutut ayun maks | Condong | Lengan (bias, amp) | Siku (dasar, amp) | Rotasi panggul |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walk | 112 | 1,4 m/s | 0,62 | 0,34 | 3 / 20 / 0° | 0 | (0,−16) (0.2,0) (0.5,0) (1,52) | 33° | 62° | 2° | (−6, 16) | (−14, 8) | 4° |
| SlowJog | 160 | 1,8 m/s | 0,44 | 0,28 | 18 / – / 18° | 4,5 cm | (0,−8) (0.15,0) (0.45,0) (1,56) | 34° | 92° | 4° | (−10, 24) | (44, 14) | 7° |
| Jog | 164 | 2,78 m/s | 0,38 | 0,28 | 24 / – / 22° | 4,5 cm | (0,−7) (0.14,0) (0.45,0) (1,62) | 38° | 96° | 5° | (−12, 30) | (46, 16) | 8° |
| Run | 176 | 4,0 m/s | 0,30 | 0,28 | 22 / – / 20° | 3,5 cm | (0,−3) (0.1,0) (0.4,0) (1,66) | 50° | 112° | 7° | (−14, 34) | (50, 18) | 9° |
| Sprint | 196 | 6,5 m/s | 0,20 | 0,28 | 24 / – / 14° | 3 cm | (0,10) (0.25,6) (0.35,8) (1,70) | 72° | 128° | 10° | (−10, 52) | (48, 22) | 10° |

Konstanta global: `ADDUCT` 9°, `CPD` 4°, `ARM_IN` 24°, `TWIST` 2,4, `TRUNK_BOB` 0,3, `SCAP` 7°, abduksi lengan 32–36°. Sudut lutut di tabel parameter = input IK relatif pose rest (pose rest sudah menekuk ±6°). Pitch telapak: − = tumit duluan, + = ujung kaki ke bawah. `land` = posisi pergelangan saat mendarat di depan pinggul, sebagai fraksi jarak tempuh selama tumpu.

**Hasil ukur** (otomatis: `blender -b Blender/SK_Runner.blend --factory-startup --python Blender/scripts/measure_gait.py`):

| Gaya | GCT | Tibia saat kontak | Pergelangan di depan pinggul | Lutut kontak | Lutut maks tumpu | Paha saat toe-off | Lutut maks ayun | Paha maks ke depan | Osilasi vertikal | Lebar langkah | Siku | Condong badan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Walk | 664 ms | +17,7° | 32 cm | 10° | 36° | −31° | 68° | 38° | 4,2 cm | 11,5 cm | 25–43° | 2,4° |
| SlowJog | 330 ms | +1,9° | 17 cm | 20° | 48° | −3° | 97° | 39° | 4,6 cm | 11,4 cm | 76–107° | 3,9° |
| Jog | 278 ms | +2,4° | 22 cm | 26° | 50° | −10° | 102° | 42° | 5,2 cm | 11,4 cm | 76–111° | 4,7° |
| Run | 205 ms | +3,8° | 23 cm | 24° | 52° | −20° | 117° | 55° | 5,2 cm | 11,4 cm | 78–117° | 6,2° |
| Sprint | 122 ms | +2,3° | 22 cm | 26° | 49° | −24° | 133° | 77° | 6,5 cm | 11,4 cm | 72–117° | 8,5° |

Lutut/siku: 0° = lurus. Tibia/paha: dari vertikal, + = ke depan. Tangan tidak pernah menyilang garis tengah. Jalan kaki memang mendarat dengan tumit dan lutut hampir lurus (tibia +17,7° normal untuk jalan).

**Dibanding acuan:**

| Aspek | Acuan | Di animasi | Sumber |
|---|---|---|---|
| Tibia saat kontak | hampir tegak; sehat ±6,4°, kelompok nyeri ±10° | 1,9–3,8° | [PMC8989488](https://pmc.ncbi.nlm.nih.gov/articles/PMC8989488/table/tbl_002), [Physio-pedia](https://www.physio-pedia.com/Assessment_of_Running_Biomechanics) |
| Lutut maks saat tumpu | ±46° (43–51°); lebih kaku = lebih ekonomis | 48–52° | [PMC8131362](https://pmc.ncbi.nlm.nih.gov/articles/PMC8131362), [meta-analisis 2024](https://link.springer.com/article/10.1007/s40279-024-01997-3) |
| Osilasi vertikal | lebih rendah = lebih ekonomis; Garmin < 6,4 cm sangat baik | 4,6–6,5 cm | [Moore 2016](https://pubmed.ncbi.nlm.nih.gov/26816209/) |
| Lebar langkah | dekat garis tengah, tidak menyilang | 11,4 cm antar pergelangan | [Arellano & Kram 2011](https://grants.hhp.uh.edu/arellano/docs/J%20Biomech%202011%20Arellano.pdf) |
| Pelvic drop | kecil; tiap +1° → odds cedera +80% | 4° (asumsi model) | [Bramah 2018](https://pubmed.ncbi.nlm.nih.gov/30193080/) |
| Lutut maks saat ayun | 90° (jog) – 125°+ (cepat) | 97–133° | [Physio-pedia: Running Biomechanics](https://www.physio-pedia.com/Running_Biomechanics) |
| Pinggul maks ke depan | ±45–55° (lari), lebih tinggi saat sprint | Run 55°, Sprint 77° | idem |
| Siku | ±90°, ayun dari bahu, tidak menyilang (tanpa ayun lengan biaya +8–13%) | 72–117°, tangan depan 15–18 cm dari garis tengah | [Outside](https://run.outsideonline.com/training/getting-started/the-basics-of-arm-form-for-runners/), [Arellano & Kram 2014](https://cob.silverchair.com/jeb/article/217/14/2456/12120/The-metabolic-cost-of-human-running-is-swinging) |

**Cek otomatis** (dicetak saat `SK_Runner_Anim.py` jalan, gagal bila > 10 mm): titik tumpu dari tanah maks 0,8–6,3 mm, selip ≤ 5,3 mm, titik terendah kedua kaki ≥ −6,3 mm (ujung sepatu di akhir tumpu Run). Tibia saat kontak juga dicetak.

| Clip | Frame (30 fps) | Durasi | Cadence dasar | Kecepatan di blend tree |
|---|---|---|---|---|
| Idle | 72 | 2,40 s | – | 0 m/s |
| Walk | 32 | 1,07 s | 112 spm | 1,4 m/s |
| SlowJog | 22 | 0,73 s | 160 spm | 1,8 m/s (9:16/km) |
| Jog | 22 | 0,73 s | 164 spm | 2,78 m/s (6:00/km) |
| Run | 20 | 0,67 s | 176 spm | 4,0 m/s (4:10/km) |
| Sprint | 18 | 0,60 s | 196 spm | 6,5 m/s (2:34/km) |

![Run 4 m/s: satu siklus dari samping (di Unity, slow-motion 0,1×)](../Docs/img/runner_anim_run.png)

## Di Unity

- Model: `Assets/_Project/Art/Models/Runner/SK_Runner.fbx` (Humanoid, 6 clip loop, material URP Lit otomatis, tekstur di `textures/`).
- Animator: `Assets/_Project/Animator/AC_Runner.controller`, satu state `Locomotion` berisi blend tree 1D dengan parameter:
  - `Speed` (m/s): memilih campuran Idle@0 → Walk@1,4 → Walk@1,6 → SlowJog@1,8 → Jog@2,78 → Run@4 → Sprint@6,5. Walk dipasang dua kali supaya campuran jalan + lari (yang terlihat kaku) hanya di 1,6–1,8 m/s, mirip transisi jalan→lari manusia (±2 m/s). Pace 7:30–9:15/km memakai campuran SlowJog–Jog (sama-sama lari).
  - `AnimSpeed`: pengali kecepatan putar. Untuk cadence tertentu: `AnimSpeed = cadence_target / cadence_dasar` (cadence dasar diinterpolasi dari tabel di atas).
- Prefab: `Assets/_Project/Prefabs/Runner.prefab` (Animator terpasang, root motion mati).

![Unity dari samping: Walk 12:00, SlowJog 8:30, Jog 6:00, Run 4:10, Sprint 2:34 /km](../Docs/img/runner_unity.png)

## Yang belum

- Rambut hanya berupa warna gelap di kulit kepala (tertutup topi). Tidak ada alis.
- Tidak ada logo/tulisan merek dan tampilan layar jam (butuh tekstur).
- Animasi procedural: pergelangan tangan dan jari tangan statis, pergelangan kaki tidak menekuk aktif di tengah tumpu (telapak rata). Untuk kualitas lebih, bisa diganti clip motion capture/Mixamo (rig sudah kompatibel).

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
