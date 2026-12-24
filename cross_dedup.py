"""Botlar arası tekrar engeli (24.12.2026): Polonya, Türkiye ve Remote botu aynı ilanı iki kez göndermesin.

Her bot gönderdiği ilanların "başlık + şirket" parmak izini SHARE_KEY ile HMAC'leyip kendi reposunda
sent_hashes.txt olarak yayınlar (satır başına 32 hex). Repolar public olsa da anahtar olmadan
hangi ilana başvurulduğu okunamaz. Diğer botlar göndermeden önce bu listeleri okur.

Bu dosya üç repoda da AYNIDIR; normalize kuralları değişirse üçünde birden değiştir.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import time
import urllib.request

HASH_FILE = "sent_hashes.txt"
REPOS = ("alperensomsek/alperen", "alperensomsek/turkish", "alperensomsek/remote")
_REFRESH_SEC = 20 * 60

_NOISE = re.compile(
    r"\((?:[mkfwdx]\s*/\s*)+[mkfwdx]\)|\b(?:m|k|f|w|e)/(?:m|k|f|w|e)(?:/(?:d|x))?\b"
    r"|\b(?:hybrid|hibrit|hybryd\w*|remote|zdaln\w*|uzaktan|on-?site|stacjonarn\w*|full[- ]time|part[- ]time|"
    r"tam zamanl[ıi]|b2b|uop|istanbul|ankara|izmir|bursa|kocaeli|t[üu]rkiye|turkey|warszawa|warsaw|krak[oó]w|"
    r"wroc[lł]aw|pozna[nń]|gda[nń]sk|poland|polska|europe|emea|worldwide)\b",
    re.IGNORECASE,
)
_COMPANY_NOISE = re.compile(
    r"\b(a\.?\s?ş\.?|anonim [şs]irketi|ltd\.?\s*[şs]ti\.?|limited [şs]irketi|san\.?|sanayi|tic\.?|ticaret|ve|holding|"
    r"grubu?|group|ltd\.?|llc|inc\.?|gmbh|s\.?a\.?|sp\.?\s?z\.?\s?o\.?\s?o\.?|t[üu]rkiye|turkey|polska|poland)\b",
    re.IGNORECASE,
)
_UNKNOWN = {"", "see link", "see job link", "seelink", "unknown", "unknown company", "n/a"}


def _clean(s: str) -> str:
    s = s.replace("İ", "i").lower().replace("ı", "i").replace("̇", "")
    s = re.sub(r"[^a-z0-9ąćęłńóśźżçğöşü]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def key(title: str, company: str) -> str:
    c = (company or "").strip().lower()
    c = "" if c in _UNKNOWN else _clean(_COMPANY_NOISE.sub(" ", c))
    return f"{_clean(_NOISE.sub(' ', title or ''))}|{c}"


def _secret() -> bytes:
    return os.getenv("SHARE_KEY", "").strip().encode()


def digest(title: str, company: str) -> str:
    return hmac.new(_secret(), key(title, company).encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def enabled() -> bool:
    return len(_secret()) >= 16


# ---------------------------------------------------------------- okuma (diğer botlar)
_cache: set[str] = set()
_loaded_at = 0.0


def _others() -> list[str]:
    me = os.getenv("GITHUB_REPOSITORY", "")
    return [r for r in REPOS if r != me]


def _fetch(repo: str) -> set[str]:
    url = f"https://raw.githubusercontent.com/{repo}/main/{HASH_FILE}?t={int(time.time())}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Cache-Control": "no-cache"}),
                                    timeout=15) as r:
            text = r.read(5_000_000).decode("ascii", "ignore")
    except Exception:
        return set()
    return {ln for ln in text.split() if re.fullmatch(r"[0-9a-f]{32}", ln)}


def other_hashes() -> set[str]:
    global _cache, _loaded_at
    if time.time() - _loaded_at > _REFRESH_SEC:  # gönderim saatlerce sürebilir; arada tazele
        fresh = set()
        for repo in _others():
            fresh |= _fetch(repo)
        _cache, _loaded_at = fresh or _cache, time.time()
    return _cache


def sent_by_other_bot(title: str, company: str) -> bool:
    if not enabled():
        return False
    norm_title = key(title, company).split("|", 1)[0]
    return len(norm_title) >= 4 and digest(title, company) in other_hashes()


# ---------------------------------------------------------------- yazma (bu bot)
def write_hashes(sent: dict, path: str = HASH_FILE):
    """sent: state.sent ({parmak izi: {"title":.., "company":..}}). Dosyayı baştan yazar (sıralı, tekrarsız)."""
    if not enabled():
        return
    hashes = sorted({digest(r.get("title", ""), r.get("company", "")) for r in sent.values()
                     if isinstance(r, dict) and r.get("title")})
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="ascii", newline="\n") as f:
        f.write("".join(h + "\n" for h in hashes))
    os.replace(tmp, path)
