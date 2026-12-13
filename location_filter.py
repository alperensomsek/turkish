"""Şehir filtresi: yalnızca İstanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir, Kütahya ya da uzaktan (remote).

Kural sırası:
  1. Konum alanlarında (JSON-LD konumu, şehir, arama kartı) izinli şehirlerden biri (ya da ilçesi) geçiyorsa → uygun
     ("İstanbul, İzmir +2" gibi çok şehirli ilanlar da uygun).
  2. Konum alanlarında uzaktan / remote / home office geçiyorsa → uygun
     (ama yalnızca yurt dışı bir ülke için uzaktansa, ör. "Remote - Germany", ret).
  3. Konum alanları başka bir Türkiye şehri ya da yurt dışı söylüyorsa → ret.
  4. Konum alanları belirsizse ("Türkiye" ya da boş) açıklamaya bakılır: "Lokasyon: İzmir" gibi açık bir konum
     satırı, tam uzaktan ifadesi ve geçen şehirler değerlendirilir. Hiç kanıt yoksa ilan elenmez.
"""
from __future__ import annotations

import re

# İzinli iller + bilinen ilçe/sanayi bölgeleri (ilan konumunda çoğu zaman ilçe yazar).
ALLOWED_RE = re.compile(
    r"\b(istanbul|i̇stanbul|İstanbul|ıstanbul|kocaeli|izmit|gebze|dilovas\w*|dar[ıi]ca|[çc]ay[ıi]rova|k[öo]rfez|kartepe|"
    r"g[öo]lc[üu]k|derince|karam[üu]rsel|kand[ıi]ra|ba[şs]iskele|bursa|nil[üu]fer|osmangazi|y[ıi]ld[ıi]r[ıi]m|gemlik|"
    r"[ıi]neg[öo]l|mudanya|mustafakemalpa[şs]a|kestel|g[üu]rsu|orhangazi|ankara|[çc]ankaya|yenimahalle|etimesgut|"
    r"[ée]sk?i[şs]ehir|odunpazar[ıi]|tepeba[şs][ıi]|bal[ıi]kesir|band[ıi]rma|edremit|g[öo]nen|ayval[ıi]k|burhaniye|"
    r"k[üu]tahya|tav[şs]anl[ıi]|simav|gediz|"
    # İstanbul ilçeleri ve iş merkezleri
    r"maslak|levent|ata[şs]ehir|kad[ıi]k[öo]y|[üu]mraniye|kartal|pendik|tuzla|beylikdüz[üu]|esenyurt|ba[gğ]c[ıi]lar|"
    r"ba[kğ][ıi]rk[öo]y|be[şs]ikta[şs]|[şs]i[şs]li|sar[ıi]yer|kozyata[gğ][ıi]|maltepe|be[yi]koz|[üu]sk[üu]dar|"
    r"esenler|g[üu]ng[öo]ren|zeytinburnu|bahçelievler|bah[çc]elievler|k[üu][çc][üu]k[çc]ekmece|b[üu]y[üu]k[çc]ekmece|"
    r"hadımk[öo]y|had[ıi]mk[öo]y|sancaktepe|sultanbeyli|[çc]ekmek[öo]y|kemerburgaz|e[yi]y[üu]p|ka[gğ][ıi]thane|"
    r"avc[ıi]lar|beyo[gğ]lu|fatih|bayrampa[şs]a|arnavutk[öo]y|silivri|[çc]atalca|sabiha g[öo]k[çc]en)\b",
    re.I)
# Kısa konum alanında uzaktan çalışma sinyali.
REMOTE_RE = re.compile(r"\b(remote\w*|uzaktan|evden [çc]al[ıi][şs]ma|home[- ]?office|work from home|wfh|"
                       r"telecommut\w*|anywhere|virtual)\b", re.I)
# Açıklamada (uzun metin) gevşek kullanımlar sayılmaz: yalnızca açık ifadeler.
STRONG_REMOTE_RE = re.compile(
    r"\b(fully|100\s*%|full[- ]time|completely|tamamen|%\s*100)\s*[- ]?(remote|uzaktan)\w*|\bremote[- ](first|only|"
    r"position|role|job|work(ing)?\s+from\s+(anywhere|home|t[uü]rkiye|turkey))\b|\buzaktan [çc]al[ıi][şs]\w*|"
    r"\bevden [çc]al[ıi][şs]\w*|\bwork(ing)? (fully )?remotely\b|\blokasyon\s*[:\-]\s*(remote|uzaktan)\b|"
    r"\blocation\s*[:\-]\s*(remote|virtual)\b",
    re.I)
# İzinli olmayan Türkiye illeri ve sık geçen ilçeleri.
OTHER_TR_CITY_RE = re.compile(
    r"\b(izmir|[İi]zmir|antalya|adana|mersin|konya|kayseri|gaziantep|[şs]anl[ıi]urfa|diyarbak[ıi]r|samsun|trabzon|"
    r"erzurum|malatya|denizli|manisa|ayd[ıi]n|mu[gğ]la|bodrum|fethiye|marmaris|alanya|tekirda[gğ]|[çc]orlu|"
    r"[çc]erkezk[öo]y|edirne|k[ıi]rklareli|sakarya|adapazar[ıi]|d[üu]zce|bolu|zonguldak|karab[üu]k|bart[ıi]n|"
    r"kastamonu|sinop|[çc]orum|amasya|tokat|sivas|ordu|giresun|rize|artvin|yozgat|k[ıi]r[şs]ehir|nev[şs]ehir|"
    r"aksaray|ni[gğ]de|karaman|isparta|burdur|afyon\w*|u[şs]ak|bilecik|yalova|[çc]anakkale|hatay|iskenderun|"
    r"osmaniye|kahramanmara[şs]|ad[ıi]yaman|elaz[ıi][gğ]|tunceli|bing[öo]l|mu[şs]|bitlis|van|hakkari|siirt|"
    r"batman|mardin|[şs][ıi]rnak|a[gğ]r[ıi]|kars|ardahan|i[gğ]d[ıi]r|erzincan|g[üu]m[üu][şs]hane|bayburt|"
    r"k[ıi]r[ıi]kkale|[çc]ank[ıi]r[ıi]|kilis|torbal[ıi]|kemalpa[şs]a|alia[gğ]a)\b", re.I)
TURKEY_RE = re.compile(r"\b(t[uü]rkiye|turkey|t[uü]rkei|turquie|turquía|TR)\b")
EUROPE_RE = re.compile(r"\b(emea|europe|avrupa|eu|cet)\b", re.I)
FOREIGN_RE = re.compile(
    r"\b(united states|usa|india|bangalore|bengaluru|hyderabad|pune|chennai|mumbai|gurgaon|noida|united kingdom|"
    r"london|manchester|edinburgh|germany|deutschland|almanya|berlin|munich|m[üu]nih|frankfurt|hamburg|france|"
    r"fransa|paris|spain|madrid|barcelona|portugal|lisbon|ireland|dublin|netherlands|hollanda|amsterdam|czech\w*|"
    r"prague|brno|romania|bucharest|cluj|hungary|budapest|singapore|china|shanghai|beijing|japan|tokyo|canada|"
    r"toronto|mexico|brazil|philippines|manila|new york|san francisco|seattle|austin|chicago|boston|sweden|stockholm|"
    r"switzerland|zurich|geneva|italy|milan|belgium|brussels|austria|vienna|denmark|copenhagen|finland|helsinki|"
    r"norway|oslo|poland|polonya|warsaw|warszawa|krak[oó]w|israel|tel aviv|dubai|uae|abu dhabi|qatar|doha|"
    r"saudi|riyadh|egypt|cairo|south africa|australia|sydney|malaysia|kuala lumpur|vietnam|ukraine|kyiv|lithuania|"
    r"vilnius|estonia|tallinn|latvia|riga|slovakia|bratislava|greece|athens|bulgaria|sofia|serbia|belgrade|croatia|"
    r"zagreb|azerbaijan|azerbaycan|baku|bak[üu]|georgia|tbilisi|kazakhstan|almaty|uzbekistan|tashkent|"
    r"northern cyprus|kktc|lefko[şs]a|girne)\b", re.I)
# Açıklamada açık konum satırı: "Lokasyon: İzmir", "Çalışma yeri: Ankara", "based in our Istanbul office".
LOCATION_LINE_RE = re.compile(
    r"(?:\blocations?|\blokasyon|[çc]al[ıi][şs]ma (yeri|lokasyonu|adresi)|i[şs] yeri|place of work|work location|"
    r"job location|based in|office in|office location|workplace|where you.ll work)\s*[:\-–]?\s*([^\n]{0,80})", re.I)
# Scraper'ın konum bulunamadığında koyduğu yer tutucular: kanıt sayılmaz.
PLACEHOLDERS = {"unknown", "see link", "", "türkiye", "turkey", "türkiye / remote"}

ALLOWED_TEXT = "İstanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir, Kütahya or remote"


def _first(pattern: re.Pattern, text: str) -> str:
    m = pattern.search(text)
    return m.group(0) if m else ""


def _judge(text: str, foreign_check: bool = True) -> tuple[str, str]:
    """Kısa konum metni için karar: ("ok"|"reject"|"unknown", sebep).

    foreign_check=False: arama kartı gibi başlık/şirket de içeren metinlerde yurt dışı adı konum sayılmaz.
    """
    if not text.strip():
        return "unknown", ""
    m = ALLOWED_RE.search(text)
    if m:
        return "ok", m.group(0)
    if REMOTE_RE.search(text):
        foreign = _first(FOREIGN_RE, text) if foreign_check else ""
        if foreign and not (TURKEY_RE.search(text) or EUROPE_RE.search(text)):
            return "reject", f"remote only from {foreign}"
        return "ok", "remote"
    city = _first(OTHER_TR_CITY_RE, text)
    if city:
        return "reject", city
    foreign = _first(FOREIGN_RE, text) if foreign_check else ""
    if foreign and not TURKEY_RE.search(text):
        return "reject", foreign
    return "unknown", ""


def location_reject(job: dict, card: str | None = None) -> str:
    """Ret sebebi döner ("City: İzmir (only ...)"); uygunsa ya da bilinmiyorsa boş string."""
    city = (job.get("city") or "").strip()
    loc = "\n".join(f for f in [job.get("location") or "", "" if city.lower() in PLACEHOLDERS else city] if f)
    card = card if card is not None else (job.get("card") or "")
    verdict, why = _judge(loc)
    if verdict == "unknown":  # kartta başlık/şirket de var: yurt dışı adları konum sayılmaz
        verdict, why = _judge(card, foreign_check=False)
    if verdict == "ok":
        return ""
    if verdict == "reject":
        return f"City: {why} (only {ALLOWED_TEXT})"

    # Konum alanları belirsiz: açıklamaya bak.
    desc = (job.get("description") or "")[:6000]
    title = job.get("title") or ""
    if REMOTE_RE.search(title) or STRONG_REMOTE_RE.search(desc):
        return ""
    for m in LOCATION_LINE_RE.finditer(desc):
        verdict, why = _judge(m.group(m.lastindex), foreign_check=False)
        if verdict == "ok":
            return ""
        if verdict == "reject":
            return f"City: {why} (only {ALLOWED_TEXT})"
    if ALLOWED_RE.search(desc):
        return ""
    city = _first(OTHER_TR_CITY_RE, f"{title}\n{desc}")
    if city:
        return f"City: {city} (only {ALLOWED_TEXT})"
    return ""


def card_wrong_city(card: str) -> str:
    """Arama kartı tek başına izinli olmayan bir şehri gösteriyorsa (detay açılmadan elemek için) sebep döner."""
    verdict, why = _judge(card or "", foreign_check=False)
    return why if verdict == "reject" else ""
