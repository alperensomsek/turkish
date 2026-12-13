# ALgpt Türkiye: İş İlanı Botu

ALgpt Türkiye, Türkiye'nin büyük şirketlerinin kariyer sayfalarını ve büyük iş sitelerini her gün tarar. Her ilanı CV'ne göre **çevrimdışı, çok dilli bir AI modeliyle** puanlar (Türkçe ve İngilizce ilanlar aynı ölçekte). Yalnızca **İstanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir, Kütahya** ya da **uzaktan** çalışılan ilanları değerlendirir. Uygun bulduğu her ilan için ilana özel bir cover letter ve senin CV düzeninde, o ilanın ATS'sine göre uyarlanmış İngilizce bir CV hazırlar ve ilanla birlikte Telegram'a gönderir.

Polonya projesinden (alperensomsek/alperen) türetildi; o proje ayrı çalışmaya devam ediyor.

```
scraper.py (gerçek Chrome + Kariyer.net HTTP)  →  analyzer.py (eleme)  →  matcher.py (AI puanı)
                                                                              ↓
                    Telegram  ←  notifier.py  ←  letters.py (cover letter) + cv_builder.py (ilana özel CV)
```

## Kaynaklar

**1. Şirket kariyer sayfaları** ([company_sites.py](company_sites.py)): ana kaynak, **563 şirket**.
- 13.12.2026'da ~890 büyük şirketten derlendi: İSO 500 ve İkinci 500, Fortune Türkiye 500, Borsa İstanbul, bankalar ve sigortalar, holdingler ve bağlı şirketleri, Türkiye'de büyük operasyonu olan çok uluslu şirketler.
- Her şirketin kariyer sayfası otomatik bulundu (ana sayfadaki "Kariyer / İnsan Kaynakları" linki ya da bilinen adres) ve doğrulandı: şirketin kendi alan adında ya da bilinen bir işe alım platformunda, içeriği kariyer sayfası.
- Türk şirketlerinin sayfaları **filtresiz**. Çok uluslu şirketlerin global sitelerinde (Workday) yalnızca Türkiye filtresi var.
- Kariyer sayfası bir tanıtım sayfasıysa bot "İş İlanları / Açık Pozisyonlar / Open Positions / Join us" linkine geçer (en fazla 2 adım). Türk işe alım sistemlerinin ilan linkleri tanınır: Koç kockariyerim `/jobAd/`, Kariyer.net, Lever, SuccessFactors, Workday...
- ~325 şirketin kariyer sayfası bulunamadı (site kapalı, Cloudflare, yalnızca LinkedIn/Kariyer.net kullanıyor). Bu şirketlerin ilanları iş sitelerinden gelir ve büyük şirket filtresinden geçer.

**2. İş siteleri** ([scraper.py](scraper.py) `SEARCH_FOLDERS`): 114 arama, anahtar kelimelerden üretilir.

| Klasör | Anahtar kelimeler |
|---|---|
| english, analyst, compliance, risk, data, quality, process, automation, operations, audit, reporting, excel, junior, programmer | İngilizce + Türkçe (analist, uyum, veri, kalite, süreç, otomasyon, operasyon, denetim, iç kontrol, raporlama, uzman yardımcısı, yazılım) |
| last_24_hours | LinkedIn son 24 saat (giriş/orta seviye ve uzaktan) |
| boards | Toptalent, Youthall, Anbean Kampüs, Coderspace, AB Proje Yönetimi, Techcareer (tüm ilanlar), LinkedIn "türkiye" + maaş filtresi |

| Site | Ayar |
|---|---|
| Kariyer.net | 7 şehrin il kodlarıyla (34, 82, 6, 16, 41, 10, 26, 43), düz HTTP, insan hızında |
| LinkedIn | Türkiye, giriş + orta seviye, misafir API'si (25 sayfaya kadar) |
| Indeed TR | Türkiye, son 14 gün |
| Glassdoor | Türkiye, son 14 gün |
| Techcareer.net | yalnızca teknik klasörler |

Yeni anahtar kelime eklemek için `SEARCH_FOLDERS` listesine yazman yeterli.

**Bot korumaları:**
- Çerez pencereleri kapatılır (Türkçe "Kabul Et / Tümünü Kabul Et" dahil). Sayfalar tek tek gezilir.
- Cloudflare'in otomatik "Just a moment" kontrolü gerçek Chrome ve kalıcı profille kendiliğinden geçer.
- **"Basılı tut" / CAPTCHA gibi insan doğrulamaları çözülmez.** Kariyer.net çok istek gelince bu doğrulamayı gösteriyor; bot bu yüzden onu yavaş ve az istekle okur. İlk doğrulamada o gün için arama kartındaki bilgiyle (başlık, şirket, şehir) devam eder ve sağlık raporuna "engel" yazar.

## Eleme ([analyzer.py](analyzer.py), [location_filter.py](location_filter.py), [big_companies.py](big_companies.py))

- **Şehir:** yalnızca İstanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir, Kütahya (ilçeleri dahil: Gebze, Nilüfer, Bandırma, Maslak, Ataşehir...) ya da uzaktan. İzmir, Antalya, Konya gibi diğer şehirler ve yurt dışı elenir. "Ankara, İzmir +2" gibi izinli şehri içeren ilanlar geçer.
- **Merdiven altı filtresi:** iş sitelerinden gelen ilanda şirket büyük şirketler listesindeyse (~890 ad + `config.BIG_COMPANY_EXTRA`) kesin geçer. Listede değilse yalnızca küçük olduğuna dair açık bir işaret varsa elenir:
  - gizli / bilinmeyen firma,
  - "Ltd. Şti.",
  - istihdam ofisi, danışmanlık / İK aracı firması, muhasebe,
  - okul, kurs, klinik, kafe, mağaza.
  - (İlk sürüm listede olmayan her şirketi eliyordu; AXA, Alstom, Eaton, IQVIA, İGA gibi büyük şirketler de gidiyordu.)
  - Kapatmak için `BIG_COMPANIES_ONLY=false`.
- **Dil:** İngilizce ya da Türkçe dışında yazılmış ilanlar elenir. İngilizce/Türkçe dışında dil şartı olan ilanlar da elenir (iyi derecede Almanca, fluent German...). "Tercih sebebi" olarak geçenler elenmez.
- **Kıdem:** Senior / Kıdemli, Manager / Müdür / Yönetici, Lead / Lider / Şef, Director elenir. "Yönetici Adayı" (MT) ve "Yönetici Yardımcısı" geçer.
- **Staj:** staj / stajyer / intern / öğrenci / part-time elenir.
- **Tecrübe:** 5 yıldan fazla isteyen ilanlar elenir (`MAX_YEARS_EXPERIENCE`; "en az 7 yıl deneyim", "3-5 yıllık tecrübe" gibi ifadeler okunur).
- **Teknoloji:** Java, .NET, C#, SAP, Salesforce... içeren ilanlar elenir.

## Puan ([matcher.py](matcher.py))
- Model: `paraphrase-multilingual-MiniLM-L12-v2` (~220 MB, CPU'da çalışır, internet ya da API gerektirmez).
- Kalibrasyon (gerçek ilanlarla): CV'ye benzerlik ilgili ilanlarda 0.40-0.76, ilgisiz ilanlarda (satış, garson, hemşire, forklift) 0.20-0.37.
- Türkçe rol adları (uyum uzmanı, iç kontrol, veri analisti, süreç geliştirme...) ve Türkçe beceri adları (veri analizi, kök neden analizi, raporlama...) tanınır.
- İngilizce isteyen ilanlar +6 puan alır; bunlar genelde kurumsal ya da uluslararası şirketler.
- Gönderim barajı `MIN_MATCH_SCORE` = 65.

## İlana özel CV ve cover letter
- **CV:** `alperen-osman-simsek.pdf` düzeninde, İngilizce.
  - Özet ilanın alanına göre değişir; İngilizce isteyen ilanda "Fluent English (C1)..." ile başlar. Çalışma izni satırı yok.
  - CV'deki hiçbir bilgi silinmez, yenisi uydurulmaz (`verify_cv`).
- **Cover letter:** ilan Türkçe yazılmışsa **Türkçe**, İngilizce yazılmışsa İngilizce. Birinci şahıs, Bursa'da yaşadığını ve çalışabileceğin şehirleri söyler.
  - Türkçe mektup: "Sayın … İşe Alım Ekibi" ile başlar, "Saygılarımla" ile biter. Kanıtlar CV'deki başarıların birebir Türkçesidir (`EVIDENCE_FIRST_TR`, aynı rakamlar). Beceri adları Türkçeleştirilir (kök neden analizi, otomasyon...).
  - Yapay zekâ kalıpları (İngilizce ve Türkçe: "tutkulu", "dinamik", "değer katmak"...) her üretimde kontrol edilir ([style_check.py](style_check.py)).

## Kullanım

```bash
pip install -r requirements.txt
python main.py --dry-run                          # Telegram'a gönderme, hafızayı kaydetme
python main.py --folders compliance --max-minutes 20
python main.py --folders companies --sites kockariyerim
python -m pytest -q tests
```

- **Bu bilgisayarda her gün:** `powershell -ExecutionPolicy Bypass -File install_task.ps1` komutu "ALgpt Turkiye Daily Jobs" görevini kurar. Polonya görevine dokunmaz.
## Online kurulum: GitHub Actions (repo: alperensomsek/turkish, public = sınırsız dakika)

Her gün iki kez kendiliğinden çalışır: 05:17 UTC (08:17 Türkiye) ve 11:47 UTC (14:47 Türkiye). Her biri 5 saat tarar; GitHub tek çalışmayı en fazla 6 saatle sınırlıyor, bu yüzden günde toplam ~10 saat iki parçaya bölündü. İkinci çalışma birincinin kaldığı yerden devam eder. *Actions → ALgpt Turkiye Daily Jobs → Run workflow* ile elle de başlatılır. Polonya botundan tamamen ayrıdır: ayrı Telegram botu, ayrı şifreli hafıza (kendi `STATE_KEY`'i).

| Secret | Değer |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Türkiye için @BotFather'dan açılan **yeni** botun token'ı |
| `TELEGRAM_CHAT_ID` | yeni bota bir mesaj attıktan sonra `https://api.telegram.org/bot<TOKEN>/getUpdates` içindeki `chat.id` |
| `STATE_KEY` | yereldeki `.env` ile aynı (Türkiye'ye özel anahtar) |
| `CANDIDATE_EMAIL` / `CANDIDATE_PHONE` / `CANDIDATE_LINKEDIN` / `CANDIDATE_LOCATION` | CV başlığındaki bilgiler |

Hata olursa Telegram'a "⚠️ ALgpt Türkiye günlük çalışması hata verdi" mesajı ve log linki gelir. GitHub sunucularının IP'si Kariyer.net'in insan doğrulamasına daha sık takılabilir; o gün Kariyer.net ilanları arama kartı bilgisiyle değerlendirilir.

## Bilinen sınırlar
- Bazı Türk şirketlerinin ilan listesi link yerine JavaScript butonlarıyla çalışıyor (ör. Akbank, Garanti BBVA). Sağlık raporunda "❌ ilan linki yok" görünen şirketler bu türden. Bu şirketlerin ilanları Kariyer.net ve LinkedIn'den gelir.
- Kariyer.net insan doğrulaması gösterebilir; bot bu doğrulamaları çözmez.
- CV her zaman İngilizce (Türkiye CV'n İngilizce); mektup ilanın diline göre değişir.
