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


def is_big_company(company: str) -> bool:
    c = fold(company)
    if c in UNKNOWN or not c:
        return False
    for k in KEYS:
        if k in AMBIGUOUS:
            # tek kelimelik genel ad: şirket adı tam bu olmalı ya da sektör sözcüğüyle devam etmeli
            if c == k or re.match(rf"{re.escape(k)} (ilac|gida|holding|saglik|hastane\w*|enerji|insaat|grup\w*|"
                                  rf"sigorta|lojistik|makarna|su|sut|et|un|hotels?|otel\w*|bank\w*|yatirim|gyo|cimento)\b", c):
                return True
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", c):
            return True
    return False
