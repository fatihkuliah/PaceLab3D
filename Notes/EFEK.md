# Efek: physics, particle, audio procedural, grafik

Kode di `PaceLab3D/Assets/_Project/Scripts/Fx/` dan `UI/LineChart.cs`. Material efek dibuat oleh `TrackSceneBuilder.FxMaterials()` di `Assets/_Project/Art/Fx/Resources/Fx/` (lewat Resources supaya shadernya ikut build).

## Deteksi kaki menapak (`Footsteps.cs`)

Semua klip lari disinkronkan blend tree: kaki kiri menapak di fase 0, kanan di fase 0,5 (lihat [RUNNER.md](RUNNER.md)). Di `LateUpdate` (setelah Animator), fase `normalizedTime` dibandingkan dengan frame sebelumnya. Kalau fase melewati 0 atau 0,5, terjadi kontak:
- **Debu** di titik antara pergelangan dan jari kaki.
- **Bunyi langkah** 3D (AudioSource `spatialBlend` 1, redaman linear 2–35 m), pitch acak ±10% agar tidak monoton.
- **Ukur form**: sudut tulang kering dari vertikal (+ = pergelangan di depan lutut), tekuk lutut, jarak kaki di depan pinggul. Kalau frame tersendat dan fase sudah lewat > 6% siklus, pengukuran dilewati karena pose bukan lagi saat kontak.

Di Unity terukur tulang kering +2,6 sampai +2,8°, lutut 25°, kaki 22 cm di depan pinggul. Angka ini sama dengan hasil `measure_gait.py` di Blender, jadi ekspor FBX tidak mengubah pose.

| Ukuran | Baik | Waspada | Buruk |
|---|---|---|---|
| Tulang kering saat kontak | < 6,4° | 6,4–10° | > 10° (overstride) |
| Lutut saat kontak | 15–35° | > 35° | < 15° (kaki lurus, mengerem) |

Sumber batas ada di [BIOMEKANIKA.md](BIOMEKANIKA.md) (PMC8989488, Physio-pedia/Souza 2016).

## Particle system (`Fx.cs`)

Satu ParticleSystem per efek untuk semua pelari, dipancarkan lewat `Emit(EmitParams)`, tanpa Instantiate per langkah ([Unity: ParticleSystem.Emit](https://docs.unity3d.com/ScriptReference/ParticleSystem.Emit.html)). Simulasi di world space.

| Efek | Setelan | Alasan |
|---|---|---|
| Debu | 5–14 partikel per langkah (naik dengan kecepatan), terlempar ke belakang dan atas, gravitasi 0,6, hambatan 3, hidup 0,35–0,7 s, membesar dan memudar | Kaki mendorong ke belakang saat toe-off; debu cepat melambat di udara |
| Confetti | 400 potongan mesh quad 3D, warna acak dari gradien, menyembur ke atas (kerucut 30°, 6–11 m/s), gravitasi 0,15, hambatan linear 0,9, noise, rotasi per sumbu, tumbukan dengan bidang lantai (pantul 0,15) | Kertas ringan: kecepatan jatuh terminal ±1,6 m/s, jadi melayang ±4 detik. Puncak ±5 m |

Pelajaran saat tuning:
- Hambatan bawaan Unity dikali ukuran partikel. Untuk confetti kecil hambatannya jadi hampir nol, sehingga perkalian itu dimatikan.
- Hambatan sebanding kuadrat kecepatan menghentikan confetti di 1,9 m, jadi dipakai hambatan linear.
- Radius tumbukan mengikuti ukuran Z partikel (1 m untuk mesh quad), jadi `radiusScale` diset 0,05. Tanpa itu confetti "melayang" 0,5 m di atas lantai.
- Confetti memakai material tanpa tekstur. Tekstur bawaan `Default-Particle` berbentuk lingkaran lembut, sehingga potongan kertas tampil sebagai titik buram.

## Physics: bendera kain (`ClothFlag.cs`)

Dua bendera kotak-kotak 1,5 × 0,95 m di tiang 3,2 m, 5 m sebelum garis finish (sisi dalam dan luar lintasan). Simulasinya memakai komponen [Unity Cloth](https://docs.unity3d.com/Manual/class-Cloth.html):
- Mesh grid 16 × 10 dibuat procedural, dengan `SkinnedMeshRenderer` (syarat Cloth).
- Kolom vertex di tiang diikat (`maxDistance` 0), sisanya bebas.
- Gaya: gravitasi, angin tetap 7 m/s² dari arah tiang (bendera membentang), hembusan acak 9 m/s². Kekakuan regang 0,95, tekuk 0,2, redaman 0,1.
- Tekstur kotak-kotak dibuat procedural, material Lit dua sisi.

Dengan angin hanya 2 m/s², bendera terkulai lurus ke bawah karena kalah oleh gravitasi 9,81 m/s². Dengan 7 m/s² bendera membentang miring dan berkibar.

## Audio procedural (`ProceduralAudio.cs`)

Klip dibuat sekali dengan `AudioClip.Create` + `SetData` ([Unity docs](https://docs.unity3d.com/ScriptReference/AudioClip.Create.html)), 44,1 kHz mono:

| Suara | Rumus |
|---|---|
| Langkah | Nada 90 Hz (dentum sol) + noise low-pass, meluruh `e^(−60t)`, 0,12 s |
| Riuh penonton | Noise disaring dua kali (low-pass), amplitudo dimodulasi pelan, 6 s. Ujungnya di-crossfade ke awal supaya loop tanpa klik |
| Peluit start | Nada 2,8 kHz yang bergetar 28 Hz (bola di dalam peluit) + harmonik ke-2, 0,7 s |

Volume diatur di **Pengaturan Suara → Efek suara** (`a_sfx`).

## Grafik hasil (`LineChart.cs`)

VisualElement UI Toolkit yang digambar dengan `Painter2D` di `generateVisualContent` ([Unity docs](https://docs.unity3d.com/Manual/UIE-generate-2d-visual-content.html)). Ada tiga grafik:
- Detak jantung per waktu, dengan garis batas zona.
- Laktat, dengan garis LT1 2 dan LT2 4 mmol/L.
- Batang waktu per 400 m.

Data diambil `Physiology.trace` tiap 2 detik waktu simulasi.

## Build WebGL

- Kompresi Gzip + *Decompression Fallback*, supaya jalan di hosting statis tanpa header `Content-Encoding` ([Unity: Deploy WebGL](https://docs.unity3d.com/Manual/webgl-deploying.html)).
- WebGL memakai level kualitas **Web** (`Web_RPAsset`: shadow 2048 px + 2 cascade + soft medium, MSAA 2×, SSAO setengah resolusi; PC tetap 4096/4 cascade/MSAA 4×) dan template `Assets/WebGLTemplates/PaceLab` (kanvas layar penuh, devicePixelRatio dibatasi 1,25 supaya layar HiDPI tidak merender 4× piksel). Build CLI: `Unity -batchmode -quit -projectPath PaceLab3D -buildTarget WebGL -executeMethod WebBuild.Build`. Sebelumnya memakai **Mobile**. Render scale aset itu diubah 0,8 → 1,0 dan upscaling FSR → Linear. Penyebabnya: shader FSR terbuang dari build WebGL, dan di Chrome semua objek padat hilang (hanya langit dan partikel yang tampil). Setelah diubah, adegan tampil normal.
