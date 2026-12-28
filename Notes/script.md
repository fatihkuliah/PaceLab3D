# Script Video Demo: PaceLab 3D

Durasi target **±6 menit**. Tiga pembicara, gantian share screen.

| Bagian | Siapa | Share screen | Waktu |
|---|---|---|---|
| 1. Pembuka | Fatih | Web (menu utama) | 0:00–0:30 |
| 2. Modeling & rigging | Hisyam | Blender | 0:30–2:00 |
| 3. Form Visualizer + Pace Simulator | Fatih | Web (WebGL) | 2:00–3:30 |
| 4. Training + Race vs AI | Rhama | Web (WebGL) | 3:30–5:15 |
| 5. Penutup | Fatih | GitHub README | 5:15–6:00 |

**Siapkan sebelum rekam:**
- Tab browser 1: https://fatihkuliah.github.io/PaceLab3D/ (sudah ter-load, fullscreen F11)
- Tab browser 2: https://github.com/fatihkuliah/PaceLab3D
- Blender: buka `Blender/SK_Runner.blend` dan `Blender/SM_FinishGantry.blend`

---

## 1. Pembuka (Fatih)

**Share:** Tab browser 1, menu utama PaceLab 3D (kamera berputar di stadion).

> Halo, kami kelompok PaceLab 3D. Saya Fatih, bersama Hisyam dan Rhama.
> PaceLab 3D adalah aplikasi interaktif 3D untuk simulasi lari di lintasan atletik 400 meter.
> Ada empat mode: Form Visualizer, Pace Simulator, Training Mode, dan Race melawan AI.
> Semua objek kami modelkan sendiri di Blender, lalu dibawa ke Unity.

---

## 2. Modeling & Rigging (Hisyam)

**Share:** Blender.

1. Buka `SM_FinishGantry.blend` → putar viewport sebentar.
   > Ini salah satu dari 12 aset yang kami buat: gantry finish, tribun, papan skor, lampu stadion, bangku, cone, pagar, dan lintasan. Semuanya dibuat lewat skrip Python Blender, jadi bisa dibangun ulang kapan saja.
2. Tunjuk folder `Blender/scripts/` sebentar (boleh di file explorer).
3. Buka `SK_Runner.blend` → tampilkan **armature** (Pose mode atau overlay bones).
   > Ini karakter pelarinya. Rig humanoid 55 tulang dengan weight paint, jadi bisa dipakai sebagai avatar Humanoid di Unity.
4. Tekan **Play** di timeline (animasi lari).
   > Animasi lari dibuat secara procedural pakai skrip: IK kaki, ayunan lengan, puntiran badan. Ada lima gaya lari dengan pace dan cadence yang berbeda, mengikuti riset biomekanika.

---

## 3. Form Visualizer + Pace Simulator (Fatih)

**Share:** Tab browser 1 (WebGL).

1. Menu utama → **Form Visualizer**.
   > Di sini kita atur pace, cadence, dan panjang langkah. Pelari langsung berubah gayanya.
2. Geser pace/cadence → tunjuk panel **Cek Form** (sudut lutut & tulang kering tiap mendarat).
3. Centang **Bandingkan dengan pelari kedua (lane 2)**, nyalakan slow-motion.
4. Tekan **C** beberapa kali.
   > Ada sembilan kamera: belakang, samping, drone, siaran TV, dan lainnya.
5. **Kembali ke menu** → **Pace Simulator** → pilih 400 m, **Mulai**, percepat waktu 10×.
   > Pace Simulator menghitung split per 400 m dan membandingkannya dengan rumus. Debu muncul di tiap langkah: itu particle system.

---

## 4. Training + Race vs AI (Rhama)

**Share:** Tab browser 1 (WebGL), lanjut.

1. Menu → **Profil Pelari**: isi umur, berat, PR 5K.
   > Dari profil ini aplikasi menghitung VDOT Daniels, zona detak jantung, dan pace latihan.
2. **Training Mode** → pilih **Interval VO2max** → tunjuk penjelasan & sumber → **Mulai latihan**, percepat waktu.
   > Ada 13 metode latihan. Tiap metode ada penjelasan, cara yang benar, dan kesalahan umum.
3. **Race Strategy vs AI** → 1600 m, 3 lawan → **Mulai**.
   - Tekan **↑/↓** untuk atur pace, **Spasi** untuk sprint akhir.
   > Lawan pakai AI berbasis state machine: pacing, drafting, menyalip, sprint akhir, dan kelelahan, ditambah model stamina.
4. Sampai finish → tunjuk **bendera Cloth**, **confetti**, dan **grafik** HR / laktat / split.
   > Bendera ini pakai physics Cloth Unity, confetti pakai gravitasi dan tumbukan. Di hasil ada grafik detak jantung, laktat, dan split.

---

## 5. Penutup (Fatih)

**Share:** Tab browser 2 (GitHub README), scroll ke tabel **Luaran** dan **Fitur bonus**.

> Semua file Blender, project Unity, dan PPT ada di GitHub ini, dan aplikasinya bisa dicoba langsung di browser lewat link di atas.
> Fitur bonus yang kami terapkan: rigging, procedural animation, AI, physics, dan particle.
> Terima kasih.

---

**Tips rekam:** OBS, 1080p, tiap orang rekam bagiannya sendiri lalu digabung. Matikan notifikasi. Kalau web patah-patah, rekam pakai Unity Editor (Play) saja, alurnya sama.
