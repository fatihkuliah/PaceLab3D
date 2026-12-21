# Biomekanika Lari: Otot, Panggul, Efisiensi

Referensi untuk form animasi lari (`Blender/scripts/SK_Runner_Anim.py`). Riset otot dipakai sebagai dasar *bentuk gerak*: tidak ditampilkan sebagai panel.

## 1. Apakah glutes aktif saat lari?

Ya. Gluteus maximus hampir diam saat jalan datar, tapi **aktivitasnya naik besar saat lari**, dan waktunya bergeser sesuai kecepatan ([Lieberman et al. 2006, J Exp Biol 209:2143](https://journals.biologists.com/jeb/article/209/11/2143/16175/The-human-gluteus-maximus-and-its-role-in-running), [PubMed](https://pubmed.ncbi.nlm.nih.gov/16709916/)).

Fungsi utamanya saat lari **bukan** "mendorong badan ke depan":
- **Gluteus maximus** menahan badan agar tidak terlipat ke depan saat kaki mendarat, dan mengerem kaki yang sedang berayun ([Lieberman 2006](https://cob.silverchair.com/jeb/article-pdf/209/11/2143/1256002/2143.pdf)). Otot ini aktif sejak akhir ayun (±80–100% siklus) sampai awal tumpu ([Chumanov et al. 2012](https://uwnmbl.engr.wisc.edu/pubs/gp12_chumanov.pdf)).
- **Gluteus medius** mulai aktif *sebelum* kaki mendarat, dengan puncak di fase loading (awal tumpu). Tugasnya menjaga panggul tetap rata dan menahan lutut agar tidak masuk ke dalam. Amplitudonya naik seiring kecepatan ([tinjauan EMG, PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC13520374); [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0966636220302083)).
- **Dorongan (propulsi) terbesar** datang dari **betis** (soleus & gastrocnemius), menurut simulasi muskuloskeletal Hamner et al. 2010 (dikutip di [Dorn et al. 2012](https://pubmed.ncbi.nlm.nih.gov/22573774/)). Semakin cepat (sprint), kontribusi otot pinggul (iliopsoas, glutes, hamstring) semakin besar ([Dorn et al. 2012, J Exp Biol 215:1944](https://cob.silverchair.com/jeb/article-pdf/215/11/1944/1445059/1944.pdf)).
- Studi tidak konsisten soal perbedaan *timing* glutes antara pelari cedera dan sehat. Meta-analisis bahkan menemukan bukti kuat **tidak ada perbedaan** amplitudo maupun waktu onset ([PMC13520374](https://pmc.ncbi.nlm.nih.gov/articles/PMC13520374)).

## 2. Pola aktivasi otot per fase → apa artinya untuk animasi

Fase 0 = kaki mendarat. Konsekuensi untuk gerak: glutes & quadriceps aktif saat mendarat → lutut menekuk *terkontrol* (pegas), tidak "duduk"; gluteus medius → panggul hanya turun sedikit; betis → tumit terangkat kuat saat toe-off; hamstring di akhir ayun → tungkai bawah ditarik balik sebelum mendarat (tidak overstride).

| Otot | Kapan aktif | Fungsi | Sumber |
|---|---|---|---|
| Gluteus maximus | akhir ayun → awal tumpu | stabilisasi badan, rem kaki ayun, ekstensi pinggul | Lieberman 2006; Chumanov 2012 |
| Gluteus medius | pra-kontak → loading (puncak) | panggul rata, lutut tidak valgus | tinjauan EMG GMed; Chumanov 2012 |
| Quadriceps (vasti) | pra-kontak → awal–tengah tumpu | meredam benturan, menopang badan | Hamner 2010 via Dorn 2012; [Chumanov 2012 (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3387288) |
| Betis (gastroc/soleus) | tumpu (puncak tengah), pra-aktivasi akhir ayun | propulsi terbesar, pegas Achilles | Hamner 2010; [Chumanov 2012](https://pmc.ncbi.nlm.nih.gov/articles/PMC3387288) |
| Fleksor pinggul (iliopsoas, rectus femoris) | pra-ayun / awal ayun (±30–50% siklus) | mengayun paha ke depan | Chumanov 2012 |
| Hamstring | ayun tengah–akhir (±70–100%) + awal tumpu | mengerem tungkai bawah, ekstensi pinggul | Chumanov 2012 |
| Tibialis anterior | awal ayun + kontak | angkat ujung kaki, kontrol telapak | Chumanov 2012 |

Semakin cepat lari, aktivasi naik dan muncul lebih awal ([PubMed 16194986](https://pubmed.ncbi.nlm.nih.gov/16194986/)). Surface EMG gluteus medius cenderung melebih-lebihkan amplitudo rata-rata.

## 3. Form yang efisien & aman (diterapkan di animasi)

| Aspek | Patokan | Nilai di animasi | Sumber |
|---|---|---|---|
| Tulang kering saat mendarat | hampir tegak; sehat ±6,4°, kelompok nyeri ±10° | 1,9–4,0° | [PMC8989488](https://pmc.ncbi.nlm.nih.gov/articles/PMC8989488/table/tbl_002), [Physio-pedia](https://www.physio-pedia.com/Assessment_of_Running_Biomechanics) |
| Lebar langkah | kaki dekat garis tengah, tidak menyilang | 11,4 cm antar pergelangan | [Arellano & Kram 2011](https://grants.hhp.uh.edu/arellano/docs/J%20Biomech%202011%20Arellano.pdf) |
| Pelvic drop (panggul sisi ayun turun) | kecil & terkontrol; tiap +1° → odds cedera +80% | 4° (asumsi model), kembali rata saat melayang | [Bramah et al. 2018, AJSM](https://pubmed.ncbi.nlm.nih.gov/30193080/) |
| Tekukan lutut maks saat menapak (leg stiffness) | ±46° (43–51°) di cadence alami; kaki lebih kaku = lebih ekonomis | 48–52° (dulu Run 58°, Sprint 63°) | [studi step rate, PMC8131362](https://pmc.ncbi.nlm.nih.gov/articles/PMC8131362); [Frontiers 2022](https://frontiersin.org/articles/10.3389/fphys.2022.940761/pdf) |
| Waktu kontak (GCT) | lebih singkat pada kecepatan lebih tinggi; tidak berhubungan langsung dengan ekonomi | SlowJog 330, Jog 278, Run 205, Sprint 122 ms | meta-analisis 2024 |
| Ayunan lengan | alami, tidak menyilang garis tengah; tanpa ayun lengan biaya energi +8–13% | siku 72–115°, tidak menyilang | [Arellano & Kram 2014](https://cob.silverchair.com/jeb/article/217/14/2456/12120/The-metabolic-cost-of-human-running-is-swinging) |
| Ekstensi pinggul saat toe-off | ±11–30° (definisi studi berbeda) | paha di belakang vertikal: Jog 10°, Run 20°, Sprint 24° (SlowJog 3°; jogging pelan memang ekstensinya kecil) | [Arciniegas et al.](https://digitalcommons.wku.edu/ijesab/vol16/iss3/350), [Biology 2022](https://iris.unipa.it/retrieve/f63fdd4e-9842-46d9-b806-866644e2ad13/biology-11-00818%20%281%29.pdf) |
| Osilasi vertikal | lebih rendah = lebih ekonomis (Garmin: < 6,4 cm sangat baik) | 4,7–6,5 cm, kurva fisika: tumpu = pegas halus, melayang = parabola balistik | [Moore 2016, Sports Med](https://pubmed.ncbi.nlm.nih.gov/26816209/); [meta-analisis 2024](https://link.springer.com/article/10.1007/s40279-024-01997-3) |
| Panjang langkah | pelari cenderung otomatis memilih yang hampir optimal; memendek ±3% tidak berpengaruh, menyimpang > 6% merugikan | cadence dari tabel | [Moore 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4887549) |
| Condong badan | dari pergelangan kaki, bukan menekuk pinggang; condong berlebih di midstance lebih sering pada pelari cedera | 4–10° | Bramah 2018; [Folland 2017](https://pubmed.ncbi.nlm.nih.gov/28263283/) |

**Ringkasan efisiensi** (Moore 2016; meta-analisis 2024): pelari yang ekonomis cenderung punya **naik-turun badan rendah**, **kaki lebih kaku seperti pegas** (leg stiffness), dan langkah yang tetap di rentang alaminya. Lama kontak dengan tanah praktis **tidak berhubungan** dengan ekonomi lari.
