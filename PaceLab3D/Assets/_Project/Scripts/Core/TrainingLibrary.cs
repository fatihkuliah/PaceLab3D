using System;
using System.Collections.Generic;
using UnityEngine;
using P = RunnerProfile;

/// Satu metode latihan: penjelasan (bersumber) + varian sesi yang bisa disimulasikan.
public class TrainingMethod
{
    public string name, category, summary, what, why, how, mistakes, intensity;
    public Func<float> keyPace;                          // pace utama (untuk target HR)
    public (string title, string url)[] sources;
    public (string name, Func<List<WorkoutSegment>> build)[] variants;
}

/// Katalog metode latihan lari. Pace dihitung dari profil (VDOT Daniels), jadi menyesuaikan kemampuan pelari.
public static class TrainingLibrary
{
    // ---- pembangun segment
    static WorkoutSegment Run(string label, float meters, float pace, bool work = true) => new(label, meters, pace, work);
    static WorkoutSegment Time(string label, float seconds, float pace, bool work = true) =>
        new(label, Mathf.Round(seconds * 1000f / pace), pace, work);
    static WorkoutSegment Jog(float seconds) => Time("Jog pemulihan", seconds, P.Recovery, false);
    static WorkoutSegment Walk(float meters) => Run("Jalan / jog pelan", meters, P.WalkPace, false);

    static List<WorkoutSegment> Reps(int n, Func<int, WorkoutSegment> rep, Func<WorkoutSegment> rest)
    {
        var l = new List<WorkoutSegment>();
        for (int i = 1; i <= n; i++)
        {
            l.Add(rep(i));
            if (i < n) l.Add(rest());
        }
        return l;
    }

    static List<WorkoutSegment> One(params WorkoutSegment[] s) => new(s);

    public static List<WorkoutSegment> WithWarmup(List<WorkoutSegment> main)
    {
        var l = new List<WorkoutSegment> { Run("Pemanasan (E)", 1600f, P.Easy, false) };
        l.AddRange(main);
        l.Add(Run("Pendinginan (E)", 800f, P.Easy, false));
        return l;
    }

    // ---- sumber yang dipakai berulang
    static readonly (string, string) SrcDaniels = ("Daniels, J. — Daniels' Running Formula (Human Kinetics, ed. 4, 2022)",
        "https://us.humankinetics.com/products/daniels-running-formula-4th-edition");
    static readonly (string, string) SrcVdot = ("VDOT O2 — Training Definitions (E, M, T, I, R)", "https://vdoto2.com/LearnMore/TrainingDefinitions");
    static readonly (string, string) SrcStoggl = ("Stöggl & Sperlich (2015) Training intensity distribution, Frontiers in Physiology",
        "https://www.frontiersin.org/articles/10.3389/fphys.2015.00295/full");

    public static readonly TrainingMethod[] All =
    {
        new()
        {
            name = "Easy Run", category = "Dasar aerobik", summary = "Lari santai, bisa sambil ngobrol",
            what = "Lari dengan pace E (easy) Daniels, ±59–74% VO2max. Napas tetap teratur dan masih bisa berbicara dalam kalimat utuh (conversational pace). Ini porsi terbesar latihan pelari: model 'polarized' pada atlet elite menunjukkan ±75–80% volume latihan dilakukan di intensitas rendah (di bawah ±2 mmol/L laktat).",
            why = "Intensitas rendah membangun fondasi aerobik: efisiensi gerak (running economy), penggunaan lemak sebagai bahan bakar, dan kemampuan menahan ambang laktat, dengan stres dan risiko cedera rendah sehingga bisa dilakukan sering. Jantung, otot, tendon, dan tulang beradaptasi terhadap beban lari.",
            how = "Mulai pelan, jaga pace E dan detak jantung di zona 2 (±60–70% HRmax). Tes bicara: kalau tidak bisa bicara dalam kalimat, terlalu cepat. Form rileks, cadence natural. Bisa ditutup dengan 4–6 strides.",
            mistakes = "Easy run terlalu cepat ('zona abu-abu') sehingga lelah untuk sesi berat, tapi juga tidak cukup keras untuk melatih threshold. Detak jantung bisa naik walau pace pelan karena panas, dehidrasi, atau kelelahan, jadi ikuti rasa dan HR, bukan pace saja.",
            intensity = "Pace E · Zona 2 · laktat < 2 mmol/L",
            keyPace = () => P.Easy,
            sources = new[] { SrcVdot, SrcStoggl, ("RunnersConnect — Recovery Runs vs Easy Runs", "https://runnersconnect.net/recovery-runs-vs-easy-runs/") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("3 km santai", () => One(Run("Easy 3 km", 3000f, P.Easy))),
                ("5 km santai", () => One(Run("Easy 5 km", 5000f, P.Easy))),
                ("8 km santai", () => One(Run("Easy 8 km", 8000f, P.Easy))),
            }
        },
        new()
        {
            name = "Recovery Run", category = "Dasar aerobik", summary = "Lari sangat pelan setelah sesi berat",
            what = "Lari pendek (±20–45 menit) dengan intensitas sangat rendah, di bawah ±65% HRmax, biasanya sehari setelah sesi keras atau long run. Usaha terasa sekitar 2 dari 10.",
            why = "Tujuannya bukan membangun kebugaran, melainkan menambah volume ringan dan membantu pemulihan setelah latihan berat sambil tetap menjaga kebiasaan lari.",
            how = "Pace jauh lebih lambat dari pace biasa (±60–90 detik/km lebih pelan). Pantau HR dan rasa usaha, bukan pace. Durasi pendek, permukaan rata.",
            mistakes = "Menjadikannya lari 'sedang'. Kalau HR terus naik walau pelan, berhenti lebih awal: itu tanda lelah, dehidrasi, atau panas.",
            intensity = "Di bawah pace E · Zona 1 · < 65% HRmax",
            keyPace = () => P.Recovery,
            sources = new[] { ("RunnersConnect — Recovery Runs vs Easy Runs", "https://runnersconnect.net/recovery-runs-vs-easy-runs/"),
                              ("Polar — Recovery run guide", "https://www.polar.com/en/guide/recovery-run/") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("3 km pemulihan", () => One(Run("Recovery 3 km", 3000f, P.Recovery))),
                ("5 km pemulihan", () => One(Run("Recovery 5 km", 5000f, P.Recovery))),
            }
        },
        new()
        {
            name = "Long Run", category = "Dasar aerobik", summary = "Lari jarak jauh di pace santai",
            what = "Lari terpanjang dalam seminggu di pace E. Bagian dari volume tinggi-intensitas rendah dalam distribusi latihan polarized/piramidal. Variasi 'fast finish' menutup beberapa km terakhir di pace maraton (M).",
            why = "Melatih daya tahan: ekonomi lari, penggunaan bahan bakar (lemak/glikogen), dan kemampuan menahan kelelahan dalam durasi lama. Versi fast finish melatih lari di pace target saat kaki sudah lelah.",
            how = "Pace E, rata dari awal. Bawa minum untuk sesi panjang. Naikkan jarak bertahap dari minggu ke minggu. Fast finish hanya di bagian akhir dan tetap terkendali.",
            mistakes = "Mulai terlalu cepat, long run dijadikan lomba, atau menaikkan jarak terlalu drastis.",
            intensity = "Pace E (opsional akhir di pace M) · Zona 2",
            keyPace = () => P.Easy,
            sources = new[] { SrcVdot, SrcStoggl },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("10 km santai", () => One(Run("Long run 10 km", 10000f, P.Easy))),
                ("15 km santai", () => One(Run("Long run 15 km", 15000f, P.Easy))),
                ("12 km, 3 km terakhir pace M", () => One(Run("Long run 9 km (E)", 9000f, P.Easy), Run("Fast finish 3 km (M)", 3000f, P.Marathon))),
            }
        },
        new()
        {
            name = "Strides", category = "Kecepatan & teknik", summary = "Akselerasi pendek 80–100 m, cepat tapi rileks",
            what = "Lari cepat pendek ±20–30 detik (±80–100 m) di ±85–95% usaha maksimal, kira-kira pace 5K sampai pace 1 mil, dengan pemulihan penuh (jalan/jog 60–90 detik). Biasanya setelah easy run atau sebagai pemanasan.",
            why = "Melatih sistem saraf merekrut dan mengoordinasikan serabut otot dengan cepat, sehingga lari di pace cepat terasa lebih efisien. Juga kesempatan latihan form (cadence tinggi, lengan, postur) tanpa membuat sesi menjadi berat.",
            how = "Mulai dari jog, naikkan kecepatan bertahap pada beberapa detik pertama (jangan meledak), tahan kecepatan dengan form rileks, lalu kurangi kecepatan pelan-pelan di 5 detik terakhir. Pulih penuh sebelum repetisi berikutnya. 4–8 repetisi, 1–2 kali seminggu.",
            mistakes = "Sprint habis-habisan atau start meledak (risiko cedera), terengah-engah di akhir (terlalu keras), pemulihan terlalu singkat, dan terlalu sering (> 3x seminggu).",
            intensity = "±Pace R (mil) · 85–95% usaha · pemulihan penuh",
            keyPace = () => P.Repetition,
            sources = new[] { ("RunnersConnect — How to Do Strides", "https://runnersconnect.net/how-to-do-strides/"),
                              ("Canadian Running — Why you should do strides", "https://runningmagazine.ca/?p=78139") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("6 × 100 m", () => Reps(6, i => Run($"Stride {i}/6", 100f, P.Repetition), () => Walk(100f))),
                ("Easy 3 km + 6 × 100 m", () =>
                {
                    var l = One(Run("Easy 3 km", 3000f, P.Easy, false));
                    l.AddRange(Reps(6, i => Run($"Stride {i}/6", 100f, P.Repetition), () => Walk(100f)));
                    return l;
                }),
                ("8 × 100 m", () => Reps(8, i => Run($"Stride {i}/8", 100f, P.Repetition), () => Walk(100f))),
            }
        },
        new()
        {
            name = "Repetition (R)", category = "Kecepatan & teknik", summary = "200–400 m cepat, pemulihan penuh",
            what = "Latihan 'R' Daniels: repetisi pendek (200–400 m) di pace R ±pace lomba 1 mil, dengan pemulihan penuh (jog sejauh repetisinya).",
            why = "Melatih kecepatan, mekanika lari, dan running economy (lari cepat dengan halus dan efisien). Bukan untuk VO2max: karena repetisi pendek dan istirahat penuh, sistem aerobik tidak ditekan maksimal.",
            how = "Lari cepat tapi rileks dan halus, fokus form. Pulih penuh supaya tiap repetisi berkualitas. Pemanasan wajib.",
            mistakes = "Istirahat dipersingkat (berubah jadi interval), atau sprint habis-habisan dengan form rusak.",
            intensity = "Pace R (1 mil) · pemulihan penuh",
            keyPace = () => P.Repetition,
            sources = new[] { SrcVdot, SrcDaniels },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("8 × 200 m, jog 200 m", () => Reps(8, i => Run($"R {i}/8 · 200 m", 200f, P.Repetition), () => Run("Jog 200 m", 200f, P.Recovery, false))),
                ("6 × 400 m, jog 400 m", () => Reps(6, i => Run($"R {i}/6 · 400 m", 400f, P.Repetition), () => Run("Jog 400 m", 400f, P.Recovery, false))),
            }
        },
        new()
        {
            name = "Tempo Run", category = "Threshold", summary = "20 menit 'comfortably hard' di ambang laktat",
            what = "Lari kontinu di pace T (threshold) Daniels, ±88% VO2max, usaha 'comfortably hard': pace yang bisa dipertahankan ±1 jam saat lomba. Daniels memilih ±20 menit: cukup menantang tapi masih segar untuk latihan besok.",
            why = "Melatih kemampuan membersihkan laktat dan menaikkan ambang laktat (LT2, ±4 mmol/L), sehingga pace yang bisa dipertahankan lama menjadi lebih cepat. Juga melatih mental untuk menahan usaha sedang-berat.",
            how = "Pemanasan 10–15 menit. Langsung masuk pace T dan jaga rata, jangan makin cepat. HR naik pelan ke zona 4. Pendinginan jog.",
            mistakes = "Lari lebih cepat dari T (berubah jadi interval VO2max dan sesinya berganti tujuan), atau tempo terlalu lama sehingga mengganggu sesi berikutnya.",
            intensity = "Pace T · Zona 3–4 · laktat ±4 mmol/L",
            keyPace = () => P.Threshold,
            sources = new[] { SrcVdot, ("Dr. Jack Daniels — threshold & cruise intervals (VDOT O2 news)", "https://news.vdoto2.com/?p=4404"),
                              ("Outside — What exactly is a tempo run", "https://www.outsideonline.com/health/running/training/what-exactly-is-a-tempo-run") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("20 menit pace T", () => One(Time("Tempo 20 menit", 1200f, P.Threshold))),
                ("25 menit pace T", () => One(Time("Tempo 25 menit", 1500f, P.Threshold))),
            }
        },
        new()
        {
            name = "Cruise Intervals", category = "Threshold", summary = "Repetisi pace T dengan istirahat singkat",
            what = "Istilah Daniels: repetisi 5–15 menit di pace T dengan istirahat singkat (±1 menit, sekitar 20% durasi repetisi). Ide dari pelatih renang yang memakai 5–6 menit di intensitas threshold dengan istirahat 1 menit.",
            why = "Efek latihan hampir sama dengan tempo kontinu, tapi total waktu di pace T bisa lebih banyak karena ada jeda singkat. Bagus untuk membangun ke tempo kontinu.",
            how = "Pace sama persis dengan tempo (jangan lebih cepat walau ada istirahat). Istirahat jog pendek, cukup 1 menit.",
            mistakes = "Lari lebih cepat dari T karena 'kan ada istirahat', atau istirahat terlalu lama sehingga efek threshold hilang.",
            intensity = "Pace T · istirahat ±1 menit jog",
            keyPace = () => P.Threshold,
            sources = new[] { ("Dr. Jack Daniels — cruise intervals (VDOT O2 news)", "https://news.vdoto2.com/?p=4404"),
                              ("RunnersConnect — Tempo vs interval", "https://runnersconnect.net/running-training-articles/tempo-intervals/") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("4 × 1600 m, jog 1 menit", () => Reps(4, i => Run($"Cruise {i}/4 · 1600 m", 1600f, P.Threshold), () => Jog(60f))),
                ("5 × 1000 m, jog 1 menit", () => Reps(5, i => Run($"Cruise {i}/5 · 1000 m", 1000f, P.Threshold), () => Jog(60f))),
                ("3 × 2000 m, jog 2 menit", () => Reps(3, i => Run($"Cruise {i}/3 · 2000 m", 2000f, P.Threshold), () => Jog(120f))),
            }
        },
        new()
        {
            name = "Interval VO2max", category = "VO2max", summary = "Repetisi 3–5 menit di pace I (≈ vVO2max)",
            what = "Latihan 'I' Daniels: repetisi keras ±3–5 menit di pace I (sekitar kecepatan saat VO2max), dengan jog pemulihan kurang lebih sama lama. Contoh klasik di lintasan: 5 × 1000 m, 6 × 800 m.",
            why = "Membebani sistem aerobik di kapasitas maksimal (VO2max): jantung memompa volume maksimal dan otot mengambil oksigen sebanyak mungkin. Repetisi 3–5 menit memberi cukup waktu bagi VO2 untuk naik mendekati maksimum.",
            how = "Pemanasan + strides dulu. Semua repetisi di pace yang sama dan konsisten. Jog pemulihan aktif. Hentikan kalau pace tidak bisa dipertahankan.",
            mistakes = "Repetisi pertama terlalu cepat lalu melambat, pace lebih cepat dari I (tidak menambah manfaat VO2max, hanya menambah kelelahan), dan volume terlalu banyak.",
            intensity = "Pace I · Zona 5 · laktat > 4 mmol/L",
            keyPace = () => P.Interval,
            sources = new[] { SrcVdot, SrcDaniels },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("5 × 1000 m, jog 3 menit", () => Reps(5, i => Run($"Rep {i}/5 · 1000 m", 1000f, P.Interval), () => Jog(180f))),
                ("6 × 800 m, jog 2,5 menit", () => Reps(6, i => Run($"Rep {i}/6 · 800 m", 800f, P.Interval), () => Jog(150f))),
                ("4 × 1200 m, jog 3 menit", () => Reps(4, i => Run($"Rep {i}/4 · 1200 m", 1200f, P.Interval), () => Jog(180f))),
            }
        },
        new()
        {
            name = "Billat 30-30", category = "VO2max", summary = "30 detik di vVO2max / 30 detik setengahnya",
            what = "Protokol Véronique Billat: 30 detik di kecepatan VO2max (vVO2max) bergantian dengan 30 detik di ±50% kecepatan tersebut, tanpa berhenti. Umumnya ±12–24 repetisi.",
            why = "Konsumsi O2 tetap tinggi beberapa detik setelah pelari melambat (VO2 lag), sehingga fase pelan tetap menjaga tubuh dekat VO2max. Studi Billat: intermittent memberi waktu di VO2max lebih lama dengan laktat lebih rendah dibanding lari kontinu di vVO2max.",
            how = "Pemanasan dulu. Fase cepat di vVO2max (sedikit lebih cepat dari pace 3K), fase pelan tetap jog, bukan berhenti. Hentikan bila fase cepat tidak bisa lagi dipertahankan.",
            mistakes = "Fase cepat dijadikan sprint, atau fase pelan dijadikan jalan/berhenti. Catatan: studi 2025 menemukan repetisi 3 menit memberi waktu > 90% VO2max lebih banyak dari 30-30, jadi gunakan sebagai variasi.",
            intensity = "vVO2max / 50% vVO2max · Zona 4–5",
            keyPace = () => P.VVO2max,
            sources = new[] { ("Billat et al. (2000) Intermittent runs at vVO2max, PubMed", "https://pubmed.ncbi.nlm.nih.gov/10638376/"),
                              ("Billat — intermittent training sustains greater volume (Coaching Science Abstracts)", "https://coachsci.sdsu.edu/csa/vol71/billat2.htm"),
                              ("Frontiers (2024) 30-s vs 3-min intervals", "https://frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2024.1507957/pdf") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("12 × 30-30", () => Reps(12, i => Time($"30\" cepat {i}/12", 30f, P.VVO2max), () => Time("30\" pelan", 30f, P.VVO2max * 2f, false))),
                ("16 × 30-30", () => Reps(16, i => Time($"30\" cepat {i}/16", 30f, P.VVO2max), () => Time("30\" pelan", 30f, P.VVO2max * 2f, false))),
            }
        },
        new()
        {
            name = "Yasso 800s", category = "VO2max", summary = "10 × 800 m, waktu = target maraton",
            what = "Dipopulerkan Amby Burfoot dari kebiasaan Bart Yasso: 10 × 800 m, waktu tiap 800 m (menit:detik) sama dengan target maraton (jam:menit). Pemulihan jog dengan durasi sama dengan repetisinya. Simulasi ini memakai prediksi maraton dari VDOT.",
            why = "Pada praktiknya ini sesi VO2max/kecepatan yang terukur. Klaim 'prediksi maraton' bersifat anekdot tanpa dasar fisiologis, jadi lebih baik memakai VDOT/Riegel untuk prediksi.",
            how = "Mulai dari 4–6 repetisi, naikkan bertahap sampai 10. Jog pemulihan sama lama dengan repetisi. Cukup 2–3 kali dalam satu program maraton 16–20 minggu.",
            mistakes = "Menganggap hasilnya pasti jadi waktu maraton, padahal maraton butuh long run dan daya tahan.",
            intensity = "Waktu 800 m = target maraton (jam→menit)",
            keyPace = () => P.Marathon * 42.195f / 60f / 0.8f,
            sources = new[] { ("RunnersConnect — Yasso 800s", "https://runnersconnect.net/yasso-800s/"),
                              ("Marathon Handbook — Yasso 800s: prediction truth", "https://marathonhandbook.com/yasso-800s") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("6 × 800 m", () => Yasso(6)),
                ("10 × 800 m", () => Yasso(10)),
            }
        },
        new()
        {
            name = "Pyramid", category = "VO2max", summary = "200-400-800-1200-800-400-200",
            what = "Interval dengan jarak repetisi naik sampai puncak lalu turun lagi, misalnya 200-400-800-1200-800-400-200 m di pace 5K dengan jog 200–400 m di antaranya.",
            why = "Menggabungkan kecepatan (repetisi pendek) dan daya tahan di pace lomba (repetisi panjang) dalam satu sesi, sekaligus melatih pacing di jarak berbeda.",
            how = "Semua repetisi di pace target yang sama (pace 5K). Jog pemulihan benar-benar santai supaya repetisi berikutnya tetap berkualitas. Mulai dari piramida pendek.",
            mistakes = "Langsung piramida panjang (200 sampai 1200 lalu kembali, volume berlebihan), atau repetisi pendek terlalu cepat.",
            intensity = "Pace 5K · Zona 4–5",
            keyPace = () => P.FiveKPace,
            sources = new[] { ("RunnersConnect — Pyramid workouts", "https://runnersconnect.net/rethinking-the-traditional-training-model/"),
                              ("Runkeeper — Track pyramid", "https://ja.runkeeper.com/training/your-weekly-running-workout-track-pyramid/") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("200-400-800-400-200", () => Pyramid(200f, 400f, 800f, 400f, 200f)),
                ("200-400-800-1200-800-400-200", () => Pyramid(200f, 400f, 800f, 1200f, 800f, 400f, 200f)),
            }
        },
        new()
        {
            name = "Fartlek", category = "Variasi", summary = "'Speed play': cepat-pelan tanpa berhenti",
            what = "Metode dari Swedia, dikembangkan Gösta Holmér akhir 1930-an. Lari kontinu dengan bagian cepat bergantian bagian santai, tanpa berhenti. Bisa bebas (berdasarkan rasa/medan) atau terstruktur.",
            why = "Melatih perpindahan kecepatan, daya tahan dan kecepatan sekaligus dengan suasana fleksibel. Karena tidak berhenti, sistem aerobik terus bekerja.",
            how = "Bagian cepat di sekitar pace T–I, bagian santai tetap jog (bukan jalan). Contoh terstruktur: 8 × (1 menit cepat / 2 menit santai).",
            mistakes = "Bagian santai dijadikan berhenti (berubah jadi interval), atau semua bagian cepat dijadikan sprint.",
            intensity = "Cepat ±antara T dan I · santai pace E",
            keyPace = () => (P.Threshold + P.Interval) / 2f,
            sources = new[] { ("Wikipedia — Fartlek", "https://en.wikipedia.org/wiki/Fartlek"),
                              ("TrainingPeaks — Fartlek workout 101", "https://www.trainingpeaks.com/blog/fartlek-workout-101/") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("8 × (1' cepat / 2' santai)", () => Reps(8, i => Time($"Cepat {i}/8 · 1'", 60f, (P.Threshold + P.Interval) / 2f), () => Time("Santai 2'", 120f, P.Easy, false))),
                ("6 × (2' T / 1' santai)", () => Reps(6, i => Time($"Cepat {i}/6 · 2'", 120f, P.Threshold), () => Time("Santai 1'", 60f, P.Easy, false))),
            }
        },
        new()
        {
            name = "Progression Run", category = "Variasi", summary = "Mulai santai, makin cepat di akhir",
            what = "Lari kontinu yang pace-nya naik bertahap. Varian umum: sepertiga (E → M → T), atau fast finish (seperempat terakhir lebih cepat).",
            why = "Melatih lari cepat saat sudah lelah, pacing, dan mental untuk menutup lomba dengan kuat. Awal yang santai juga berfungsi sebagai pemanasan alami.",
            how = "Naikkan pace bertahap, bukan tiba-tiba. Bagian akhir terkendali (pace T), bukan sprint. Pendinginan setelahnya. Cukup tiap 1–2 minggu.",
            mistakes = "Mulai terlalu cepat sehingga tidak ada ruang untuk naik, atau bagian akhir dijadikan lomba.",
            intensity = "E → M → T",
            keyPace = () => P.Marathon,
            sources = new[] { ("Marathon Handbook — Progression runs", "https://marathonhandbook.com/progression-runs/"),
                              ("Garmin — How to: progression runs", "https://www.garmin.com/en-US/blog/fitness/how-to-progression-runs/") },
            variants = new (string, Func<List<WorkoutSegment>>)[]
            {
                ("6 km: 2 E / 2 M / 2 T", () => One(Run("2 km pace E", 2000f, P.Easy), Run("2 km pace M", 2000f, P.Marathon), Run("2 km pace T", 2000f, P.Threshold))),
                ("8 km fast finish (2 km akhir T)", () => One(Run("6 km pace E", 6000f, P.Easy), Run("2 km pace T", 2000f, P.Threshold))),
            }
        },
    };

    static List<WorkoutSegment> Yasso(int n)
    {
        float repTime = P.Marathon * 42.195f / 60f;      // detik maraton/60 -> mm:ss untuk 800 m
        return Reps(n, i => Run($"Yasso {i}/{n} · 800 m", 800f, repTime / 0.8f), () => Run("Jog 400 m (sama waktu)", 400f, repTime / 0.4f, false));
    }

    static List<WorkoutSegment> Pyramid(params float[] d)
    {
        var l = new List<WorkoutSegment>();
        for (int i = 0; i < d.Length; i++)
        {
            l.Add(Run($"{i + 1}/{d.Length} · {d[i]:0} m", d[i], P.FiveKPace));
            if (i < d.Length - 1) l.Add(Run(d[i] >= 800f ? "Jog 400 m" : "Jog 200 m", d[i] >= 800f ? 400f : 200f, P.Recovery, false));
        }
        return l;
    }

    public static void SelfTest()
    {
        foreach (var m in All)
            foreach (var (vn, build) in m.variants)
            {
                var segs = build();
                Debug.Assert(segs.Count > 0, m.name + " " + vn);
                foreach (var s in segs) Debug.Assert(s.distance > 0f && s.pace > 100f && s.pace < 1200f, $"{m.name} {vn}: {s.label}");
            }
    }
}
