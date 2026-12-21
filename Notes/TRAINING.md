# Training Mode, Profil Pelari & Data Jam Lari

Dokumen ini adalah referensi untuk `TrainingLibrary.cs`, `RunnerProfile.cs`, `Physiology.cs`, dan `CameraRig.cs`.
Teks yang tampil di aplikasi merangkum sumber di bawah. Bagian yang merupakan **asumsi model** (tidak bersumber) ditandai jelas.

## 1. Profil pelari → pace & zona

| Besaran | Rumus | Sumber |
|---|---|---|
| Biaya O2 lari | VO2 = −4,60 + 0,182258·v + 0,000104·v² (v m/menit) | Daniels & Gilbert, *Oxygen Power* (1979); [rumus](https://gist.github.com/jogo3000/901d74eb73b020e1a8f08009bbe3d3a7), [intervals.icu](https://forum.intervals.icu/t/script-for-calculating-jack-daniels-vdot/131024) |
| %VO2max yang bisa dipertahankan t menit | 0,8 + 0,1894393·e^(−0,012778t) + 0,2989558·e^(−0,1932605t) | idem |
| VDOT | VO2(pace lomba) / %VO2max(t) — 5K 25:00 → 38,3 | idem |
| Pace latihan | E ±70%, T ±88%, I ±97,5% VO2max; M = prediksi maraton; R = pace 1 mil | [VDOT O2 Training Definitions](https://vdoto2.com/LearnMore/TrainingDefinitions), Daniels' Running Formula ed. 4 |
| HRmax | 208 − 0,7 × umur | [Tanaka, Monahan & Seals 2001, JACC 37(1)](https://pubmed.ncbi.nlm.nih.gov/11153730/) (SEE ±10 bpm) |
| HR dari intensitas | %HRR ≈ %VO2R | [Swain & Leutholtz 1997 / ACSM](https://www.jssm.org/jssm-05-662.xml-Fulltext) |
| Zona HR | Z1 50–60, Z2 60–70, Z3 70–80, Z4 80–90, Z5 90–100 %HRmax | [Manual Garmin](https://www8.garmin.com/manuals-apac/webhelp/forerunner245245music/EN-SG/GUID-931BB1F6-0716-4387-9EB0-E6EEDBF5DD09-9894.html) |

Cek (VDOT 38,3): E 6:19, M 5:38, T 5:16, I 4:51 /km; maraton 3:57:55. Hasil ini cocok dengan tabel Daniels.

## 2. Data jam lari (`Physiology.cs`)

| Data | Model | Sumber / status |
|---|---|---|
| VO2 | Kebutuhan Daniels (jalan: ACSM 0,1·v + 3,5), dibatasi VO2max, respons orde-1 τ 30 s naik / 40 s turun | [VO2 kinetics τ ±15–40 s (PMC5623047)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5623047/); [ACSM metabolic equations](https://www.depts.ttu.edu/ksm/_documents/grad/acsm_comps/6c-23-2013_HFI_Metabolic_Calculations.pdf) |
| Detak jantung | %HRR = %VO2R + cardiac drift; τ 25 s naik / 50 s turun | Rumus bersumber; **τ & drift (0–0,4 bpm/menit, maks 10) = asumsi model** |
| Laktat | Ls = 0,9 + 0,00716·e^(6,9·%VO2max): ±1 istirahat, 2 di ±73% (LT1), 4 di 88% (LT2 ≈ pace T), ±8 di VO2max; τ 90 s naik / 7 menit turun | LT1 ±2 & LT2/OBLA ±4 mmol/L: [Wikipedia](https://en.wikipedia.org/wiki/Lactate_threshold), [Suunto](https://www.suunto.com/sports/News-Articles-container-page/lactate-threshold/). **Bentuk kurva & τ = asumsi model** (ambang individu bervariasi 1,4–7,5 mmol/L) |
| Kalori | VO2 (L/menit) × ±5 kkal/L | Pengetahuan umum fisiologi (≈4,8–5,0 kkal/L O2) |
| Beban latihan | TRIMP Banister: menit × HRr × 0,64·e^(1,92·HRr) (pria) | [Polar Training Load Pro white paper](https://www.polar.com/sites/default/files/static/science/white-papers/polar-training-load-pro-white-paper.pdf) |
| Cadence, langkah | Dari `RunnerMotor` | — |
| GCT, osilasi vertikal, vertical ratio | Diukur dari animasi (Jog 293 ms / 6,7 cm, Run 232 / 8,0, Sprint 153 / 6,4), diinterpolasi per kecepatan; VR = VO / langkah | Definisi: [Garmin running dynamics](https://www8.garmin.com/manuals/webhelp/GUID-9D99A9D4-467A-4F1A-A0EA-023184FEA3DD/EN-US/GUID-62A09512-518A-424A-8491-FE2B80CD2091.html) |

> Semua data adalah **simulasi edukatif**, bukan diagnosis medis. Jam lari asli juga hanya memperkirakan laktat dan VO2max.

## 3. Metode latihan

| Metode | Inti | Sesi di aplikasi | Sumber |
|---|---|---|---|
| Easy Run | Pace E, bisa ngobrol, Z2; ±75–80% volume pelari elite di intensitas rendah | 3 / 5 / 8 km | [VDOT O2](https://vdoto2.com/LearnMore/TrainingDefinitions), [Stöggl & Sperlich 2015](https://www.frontiersin.org/articles/10.3389/fphys.2015.00295/full), [RunnersConnect](https://runnersconnect.net/recovery-runs-vs-easy-runs/) |
| Recovery Run | 20–45 menit, < 65% HRmax, usaha ±2/10 | 3 / 5 km | [RunnersConnect](https://runnersconnect.net/recovery-runs-vs-easy-runs/), [Polar](https://www.polar.com/en/guide/recovery-run/) |
| Long Run | Lari terpanjang di pace E, opsi fast finish pace M | 10 / 15 km, 9E + 3M | Daniels; Stöggl & Sperlich |
| Strides | 20–30 s / ±100 m di 85–95% usaha, naik bertahap, rileks, pulih penuh 60–90 s, 4–8× | 6×100, easy + 6×100, 8×100 | [RunnersConnect](https://runnersconnect.net/how-to-do-strides/), [Canadian Running](https://runningmagazine.ca/?p=78139), [COROS](https://coros.com/stories/coros-coaches/the-benefits-of-strides) |
| Repetition (R) | 200–400 m pace 1 mil, pulih penuh, untuk ekonomi & kecepatan | 8×200, 6×400 | VDOT O2, Daniels |
| Tempo Run | Pace T ±88% VO2max, "comfortably hard", ±20 menit | 20 / 25 menit | [Daniels (VDOT news)](https://news.vdoto2.com/?p=4404), [Outside](https://www.outsideonline.com/health/running/training/what-exactly-is-a-tempo-run) |
| Cruise Intervals | Repetisi T 5–15 menit, istirahat ±1 menit | 4×1600, 5×1000, 3×2000 | [Daniels (VDOT news)](https://news.vdoto2.com/?p=4404), [RunnersConnect](https://runnersconnect.net/tempo-intervals/) |
| Interval VO2max | Pace I, repetisi 3–5 menit, jog ±sama lama | 5×1000, 6×800, 4×1200 | VDOT O2, Daniels |
| Billat 30-30 | 30 s vVO2max / 30 s 50% vVO2max | 12× / 16× | [Billat 2000 (PubMed)](https://pubmed.ncbi.nlm.nih.gov/10638376/), [Coaching Sci. Abstracts](https://coachsci.sdsu.edu/csa/vol71/billat2.htm), [Frontiers 2024](https://frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2024.1507957/pdf) |
| Yasso 800s | 10×800 m, waktu mm:ss = target maraton jj:mm (anekdot) | 6× / 10× | [RunnersConnect](https://runnersconnect.net/yasso-800s/), [Marathon Handbook](https://marathonhandbook.com/yasso-800s) |
| Pyramid | 200-400-800-(1200)-800-400-200 pace 5K | pendek / panjang | [RunnersConnect](https://runnersconnect.net/rethinking-the-traditional-training-model/), [Runkeeper](https://ja.runkeeper.com/training/your-weekly-running-workout-track-pyramid/) |
| Fartlek | "Speed play", Gösta Holmér (Swedia, 1930-an), kontinu tanpa berhenti | 8×(1'/2'), 6×(2'T/1') | [Wikipedia](https://en.wikipedia.org/wiki/Fartlek), [TrainingPeaks](https://www.trainingpeaks.com/blog/fartlek-workout-101/) |
| Progression Run | Mulai santai, makin cepat (E→M→T / fast finish) | 6 km thirds, 8 km fast finish | [Marathon Handbook](https://marathonhandbook.com/progression-runs/), [Garmin](https://www.garmin.com/en-US/blog/fitness/how-to-progression-runs/) |

Di aplikasi, setiap metode punya teks lengkap: *Apa itu*, *Cara kerja & fungsi*, *Cara melakukan yang benar*, *Kesalahan umum*, *Intensitas untukmu* (pace + perkiraan HR & laktat dari profil), dan tombol sumber yang membuka URL. Segment berbasis waktu dikonversi ke jarak dengan pace target. Istirahat jalan memakai 8:00/km (bukan berhenti). Ada opsi pemanasan 1,6 km + pendinginan 800 m.

## 4. Sudut pandang kamera

Belakang, Samping, Depan, Orbit (drag klik kanan + scroll), **Mata pelari** (dari tulang kepala, ikut naik-turun), **Drone**, **Atas** (top-down), **Siaran TV** (dari luar lintasan, lensa tele FOV 24°), Stadion. Pilih lewat bar tombol di bawah layar atau tombol **C**.
