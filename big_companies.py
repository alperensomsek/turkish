"""Büyük şirket filtresi: iş sitelerinden (Kariyer.net, LinkedIn, Indeed...) gelen ilan yalnızca şirketi
Türkiye'nin büyük şirketleri listesinde (company_sites.py) ya da config.BIG_COMPANY_EXTRA'da varsa geçer.

Neden: Alperen "merdiven altı", küçük ya da bilinmedik yerlerde çalışmak istemiyor. Şirket kariyer
sayfalarından gelen ilanlar zaten bu listeden olduğu için filtre onlara uygulanmaz.

Eşleşme esnek: "Koç Holding" listede varsa "Koç Sistem", "KOÇ SİSTEM BİLGİ VE İLETİŞİM HİZMETLERİ A.Ş." de geçer;
şirket türü ekleri (A.Ş., San. ve Tic., Ltd. Şti., Holding, Türkiye...) ve Türkçe karakter farkları yok sayılır.
"""
from __future__ import annotations

import re

from company_sites import BIG_COMPANY_NAMES, COMPANY_CAREER_SITES
from config import BIG_COMPANY_EXTRA

_TR = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "â": "a", "î": "i", "û": "u",
                     "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u"})
_SUFFIX = re.compile(
    r"\b(a\s?s|anonim sirketi|ltd|sti|limited sirketi|san|sanayi|tic|ticaret|ve|holding|grubu?|group|topluluğu|"
    r"toplulugu|turkiye|turkey|tr|inc|llc|gmbh|co|company|sirketi|hizmetleri|teknoloji(leri)?|tech)\b")
# Tek başına çok genel olan kısa adlar (yanlış eşleşmesin diye en az bu kadar harf)
MIN_KEY = 3


def fold(name: str) -> str:
    s = (name or "").translate(_TR).lower()
    s = re.sub(r"[^a-z0-9& ]+", " ", s)
    s = _SUFFIX.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def _keys() -> list:
    names = [n for n, _ in COMPANY_CAREER_SITES if n] + list(BIG_COMPANY_NAMES) + list(BIG_COMPANY_EXTRA)
    keys = {fold(n) for n in names}
    # "Garanti BBVA" gibi çok kelimeli adların ilk kelimesi tek başına da marka olabilir ("Turkcell Superonline")
    keys |= {k.split()[0] for k in list(keys) if " " in k and len(k.split()[0]) >= 4}
    return sorted((k for k in keys if len(k) >= MIN_KEY), key=len, reverse=True)


KEYS = _keys()
UNKNOWN = {"", "unknown", "gizli firma", "gizli", "confidential", "firma bilgisi gizli"}
# Gündelik kelime olan marka adları: yalnızca şirket adının tamamıyla eşleşirse sayılır
# ("Kale Grubu" büyük şirket ama "Kale Danışmanlık" değil).
AMBIGUOUS = {"kale", "park", "network", "loft", "mado", "zen", "nef", "dap", "summa", "jumbo", "gama", "karaca",
             "polat", "global", "metro", "star", "smart", "assan", "hayat", "yasar", "anadolu", "mutlu", "kiler",
             "eren", "aksa", "akfen", "ozak", "ulusoy", "ekol", "dorce", "kuzu", "nurol", "limak", "torunlar",
             "kolin", "kipa", "evkur", "eti", "tat", "pinar", "kervan", "elvan", "tadim", "aytac", "selva", "durum",
             "filiz", "oltan", "sirma", "erikli", "chakra", "derimod", "sarar", "penti", "colin", "twist", "deva",
             "nobel", "bilim", "santa", "world", "atabay", "medipol", "memorial", "liv", "florence", "medicana"}


_SECTOR = (r"(ilac|gida|holding|saglik|hastane\w*|enerji|insaat|grup\w*|sigorta|lojistik|makarna|su|sut|et|un|"
           r"hotels?|otel\w*|bank\w*|yatirim|gyo|cimento)")
_AMBIG_RE = re.compile(rf"^(?:{'|'.join(map(re.escape, sorted(AMBIGUOUS, key=len, reverse=True)))})(?: {_SECTOR}\b.*)?$")
_PLAIN = [k for k in KEYS if k not in AMBIGUOUS]
_PLAIN_RE = re.compile(rf"(?<![a-z0-9])(?:{'|'.join(map(re.escape, _PLAIN))})(?![a-z0-9])")


def is_big_company(company: str) -> bool:
    c = fold(company)
    if c in UNKNOWN or not c:
        return False
    # tek kelimelik genel ad: şirket adı tam bu olmalı ya da sektör sözcüğüyle devam etmeli
    return bool(_AMBIG_RE.match(c) or _PLAIN_RE.search(c))


# --- Merdiven altı filtresi -----------------------------------------------------------------------
# İlk sürüm yalnızca listedeki ~890 şirketi kabul ediyordu; AXA, Alstom, Eaton, IQVIA, MUFG, İGA gibi gerçekten büyük
# şirketleri de eledi (iki çalışmada 1426 ilan). Artık liste "kesin büyük" demek; listede olmayan şirket ancak
# küçük/belirsiz olduğuna dair açık bir işaret varsa elenir.
SMALL_SIGNS = re.compile(
    r"\b(ltd|limited|sahis|şahıs)\b|istihdam ofisi|\bosb\b|organize sanayi|koleji?|okullar[ıi]?\b|anaokul|kres|kreş|"
    r"etut|etüt|dershane|kurs merkezi|ozel ders|özel ders|poliklinik|klinik\b|muayenehane|eczanesi?\b|"
    r"danismanlik|danışmanlık|muhasebe|mali musavir|mali müşavir|accounting & tax|emlak|gayrimenkul ofisi|"
    r"kuafor|kuaför|guzellik|güzellik|cafe|kafe|restoran|lokanta|pastane|firin|fırın|market\b|butik|"
    r"jobgether|crossing hurdles|mindpicked|dataannotation|outlier|mercor|alignerr|braintrust|toptal\b", re.I)


def small_company_reason(company: str) -> str:
    """Boş = geçer. Doluysa elenme sebebi."""
    c = fold(company)
    # Firma bilerek gizlenmişse elenir. Ad hiç okunamadıysa ("Unknown": Techcareer, Toptalent gibi siteler adı
    # sayfada standart biçimde vermiyor) elemek yerine geçirilir; şehir/kıdem/puan filtreleri yine uygulanır.
    if re.search(r"\bgizli\b|confidential", c):
        return "hidden company"
    if c in UNKNOWN or not c:
        return ""
    if is_big_company(company):
        return ""
    if SMALL_SIGNS.search(company or "") or SMALL_SIGNS.search(c):
        return f"small company ({company[:40]})"
    return ""
