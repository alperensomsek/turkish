"""Gerçek Chrome ile ilan toplayıcı.

Neden gerçek Chrome + görünür pencere?
  Test (2026-11-14): Pracuj, Indeed, Glassdoor, JobLeads headless tarayıcıda Cloudflare
  "Just a moment..." / "Blocked" sayfasına takılıyor; patchright + sistem Chrome'u + headed
  modda hepsi açılıyor. Pencere ekran dışına konur, çalışırken seni rahatsız etmez.
  Linux/GitHub Actions'ta xvfb (sanal ekran) ile çalışır.

Akış: Word dosyasındaki sırayla klasör klasör, link link. Süre dolarsa kaldığı yer
state.json'a yazılır, sonraki çalışma oradan devam eder.
"""
from __future__ import annotations

import html as html_lib
import json
import os
import random
import re
import time
from collections import defaultdict
from urllib.parse import parse_qsl, quote_plus, urlencode, urljoin, urlsplit, urlunsplit

try:  # patchright: otomasyon izlerini gizleyen Playwright sürümü
    from patchright.sync_api import sync_playwright
    STEALTH = True
except ImportError:  # pragma: no cover
    from playwright.sync_api import sync_playwright
    STEALTH = False

from company_sites import COMPANY_BY_URL, COMPANY_CAREER_SITES
from config import (BROWSER_CHANNEL, BROWSER_PROFILE_DIR, BROWSER_WINDOW, COMPANY_MAX_PAGES, DISABLED_SITES,
                    HEADLESS, LINKEDIN_MAX_PAGES, MAX_JOBS_PER_SITE, MAX_PAGES, REQUEST_DELAY,
                    STOP_AFTER_SEEN_PAGES)
from location_filter import card_wrong_city
from state import canonical_url


def _sleep():
    time.sleep(random.uniform(*REQUEST_DELAY))


def _clean_text(raw: str, limit: int = 5000) -> str:
    # Güvenlik: saldırganın kontrol ettiği sayfa metni regex'ten ÖNCE kısaltılır (dev metinle yavaşlatma).
    text = re.sub(r"\n{2,}", "\n", (raw or "")[:limit * 4])
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()[:limit]


def _strip_html(raw: str) -> str:
    raw = (raw or "")[:50000]  # güvenlik: regex'ten önce kısalt
    text = re.sub(r"<(br|/p|/li|/h\d)[^<>]*>", "\n", raw, flags=re.I)
    text = re.sub(r"<[^<>]+>", " ", text)
    return _clean_text(html_lib.unescape(text))


def site_label(url: str) -> str:
    if COMPANY_BY_URL.get(url):  # şirket kariyer sayfası: rapor ve Telegram'da şirket adıyla görünsün
        return re.sub(r"[^a-z0-9]+", "", COMPANY_BY_URL[url].lower()) or "company"
    host = urlsplit(url).netloc.lower().replace("www.", "")
    parts = host.split(".")
    if len(parts) >= 3 and parts[0] in {"tr", "en", "jobs"}:
        parts = parts[1:]
    return parts[0]


COOKIE_BUTTONS = [
    "#onetrust-accept-btn-handler", "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",
    "[data-test='button-submitCookie']", "button:has-text('Accept all')", "button:has-text('Accept All')",
    # Türkçe çerez pencereleri
    "button:has-text('Tümünü Kabul Et')", "button:has-text('Tüm Çerezleri Kabul Et')", "button:has-text('Tümünü kabul et')",
    "button:has-text('Kabul Et')", "button:has-text('Kabul et')", "button:has-text('Kabul Ediyorum')",
    "button:has-text('Onayla')", "button:has-text('Anladım')", "a:has-text('Kabul Et')",
    "button:has-text('Accept')", "button:has-text('I agree')",
    "button[id*='cookie' i]", "button[class*='cookie' i]",
]
CLOSE_BUTTONS = ["[data-test='button-close']", "button[aria-label='Close']", "button[aria-label='Dismiss']"]


def _handle_modals(page, cookies_only: bool = False):
    for sel in COOKIE_BUTTONS + ([] if cookies_only else CLOSE_BUTTONS):
        try:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=150):
                btn.click(timeout=1000)
                time.sleep(0.2)
        except Exception:
            continue


def _scroll_page(page, scrolls: int = 8):
    for _ in range(scrolls):
        try:
            page.mouse.wheel(0, 1800)
        except Exception:
            return
        time.sleep(0.45)


BLOCK_MARKERS = re.compile(
    r"just a moment|performing security verification|verify(ing)? you are (a )?human|"
    r"additional verification required|checking your browser|are you a robot|access denied|"
    r"^blocked\b|captcha",
    re.I,
)


class BlockedPage(Exception):
    """Cloudflare / captcha sayfası beklemeye rağmen geçilemedi."""


def _is_blocked(page) -> bool:
    try:
        head = f"{page.title()}\n{page.inner_text('body', timeout=2500)[:600]}"
    except Exception:
        return False
    return bool(BLOCK_MARKERS.search(head))


def _wait_challenge(page, max_seconds: float = 25) -> bool:
    """Cloudflare JS doğrulaması gerçek Chrome'da genelde 3-10 sn'de kendiliğinden geçer."""
    end = time.monotonic() + max_seconds
    while _is_blocked(page):
        if time.monotonic() > end:
            return False
        time.sleep(1.5)
    return True


# ---------------------------------------------------------------------------
# Detay sayfası okuma
# ---------------------------------------------------------------------------
def _find_job_posting(obj):
    if isinstance(obj, list):
        for item in obj:
            found = _find_job_posting(item)
            if found:
                return found
    elif isinstance(obj, dict):
        t = obj.get("@type")
        if t == "JobPosting" or (isinstance(t, list) and "JobPosting" in t):
            return obj
        if "@graph" in obj:
            return _find_job_posting(obj["@graph"])
    return None


def _extract_json_ld(page) -> dict:
    try:
        blobs = page.eval_on_selector_all("script[type='application/ld+json']", "els => els.map(e => e.textContent)")
    except Exception:
        return {}
    for blob in blobs:
        try:
            posting = _find_job_posting(json.loads(blob))
        except Exception:
            continue
        if not posting:
            continue
        org = posting.get("hiringOrganization") or {}
        if isinstance(org, list):
            org = org[0] if org else {}
        locs = posting.get("jobLocation") or []
        locs = locs if isinstance(locs, list) else [locs]
        places = []  # çok lokasyonlu ilanlarda hepsi (konum kapısı için)
        for loc in locs:
            addr = loc.get("address", {}) if isinstance(loc, dict) else {}
            if isinstance(addr, dict):
                country = addr.get("addressCountry") or ""
                country = country.get("name", "") if isinstance(country, dict) else country
                places.append(", ".join(str(x) for x in (addr.get("addressLocality"), addr.get("addressRegion"),
                                                         country) if x))
            elif isinstance(addr, str):
                places.append(addr)
        city = next((p.split(",")[0] for p in places if p), "")
        if str(posting.get("jobLocationType", "")).upper() == "TELECOMMUTE":
            city = f"{city} / Remote" if city else "Remote"
            places.append("Remote")
        return {
            "title": html_lib.unescape(str(posting.get("title") or "")).strip(),
            "company": html_lib.unescape(str(org.get("name") if isinstance(org, dict) else org or "")).strip(),
            "city": str(city).strip(),
            "description": _strip_html(str(posting.get("description") or "")),
            "date_posted": str(posting.get("datePosted") or "")[:10],
            "location": " | ".join(p for p in places if p),
        }
    return {}


TITLE_SELECTORS = ["[data-test='text-positionName']", "[data-testid='vj-job-title']",
                   "[data-testid='jobsearch-JobInfoHeader-title']", "h1"]
COMPANY_SELECTORS = [
    "[data-test='text-employerName']", "[data-testid='inlineHeader-companyName'] a", ".topcard__org-name-link", ".top-card-layout__second-subline a",
    "[data-testid='inlineHeader-companyName']", "[data-company-name]", "[data-test='employer-name']",
    "[data-test='text-companyName']", "[data-testid='company-name']", "a[href*='/companies/'] h2",
    "[class*='company-name' i]", "[class*='companyName' i]", "[itemprop='hiringOrganization'] [itemprop='name']",
]
DESCRIPTION_SELECTORS = [
    "[data-test='section-offerview']", "#offer-description", "#jobDescriptionText", ".show-more-less-html__markup", "[data-test*='section-description']",
    "[data-test='offer-description']", "[class*='JobDetails_jobDescription' i]", ".job-description", ".job-details",
    "[class*='job-description' i]", "[class*='JobDescription' i]", ".description", "article", "[role='main']", "main",
]
GENERIC_TITLES = {"view offer", "apply", "apply now", "see more", "details", "more", "job opportunity", "zobacz",
                  "sprawdź", "see details", "read more"}


def _first_text(page, selectors, min_len=1, timeout=1500) -> str:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() == 0:
                continue
            txt = (loc.inner_text(timeout=timeout) or "").strip()
            if len(txt) >= min_len:
                return txt
        except Exception:
            continue
    return ""


def _company_from_url(url: str) -> str:
    m = re.search(r"/jobs/view/.+-at-([a-z0-9-]+?)-\d{6,}", url)
    return m.group(1).replace("-", " ").title() if m else ""


def _title_from_document(page) -> str:
    try:
        t = (page.title() or "")[:300]  # güvenlik: dev <title> ile regex yavaşlatmasını önle
    except Exception:
        return ""
    t = re.sub(r"^(job|praca|oferta pracy|oferta)\s*:?\s*", "", t, flags=re.I)
    return re.split(r"\s[|–—-]\s", t)[0].strip()


# LinkedIn gerçek Chrome'a giriş duvarı gösteriyor; giriş istemeyen "guest" uç noktaları kullanılır.
LI_DROP = {"currentJobId", "origin", "refresh", "eBP", "refId", "trackingId", "referralSearchId"}


def linkedin_guest_search_url(url: str, start: int = 0) -> str:
    q = [(k, v) for k, v in parse_qsl(urlsplit(url).query) if k not in LI_DROP]
    return "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?" + urlencode(q + [("start", str(start))])


def set_query_param(url: str, key: str, value) -> str:
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k != key] + [(key, str(value))]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q), p.fragment))


def _linkedin_id(url: str) -> str:
    m = re.search(r"/jobs/view/(?:[^/?]*?-)?(\d{6,})", url) or re.search(r"currentJobId=(\d+)", url)
    return m.group(1) if m else ""


def _read_detail(page, url: str, fallback_title: str) -> dict | None:
    li_id = _linkedin_id(url) if "linkedin.com" in url else ""
    if li_id:
        url = f"https://www.linkedin.com/jobs/view/{li_id}"
        page.goto(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{li_id}", timeout=30000,
                  wait_until="domcontentloaded")
    else:
        safe_goto(page, url, timeout=30000)
    time.sleep(0.8)
    if not _wait_challenge(page):
        raise BlockedPage(url)
    # Önce oku, sonra sadece çerez onayına dokun (kapat butonları Pracuj'da giriş penceresi açıyor).
    ld = _extract_json_ld(page)
    if not ld:
        _handle_modals(page, cookies_only=True)
    if fallback_title.lower() in GENERIC_TITLES:
        fallback_title = ""
    title = (ld.get("title") or _first_text(page, ["h2.top-card-layout__title"] if li_id else [], timeout=800)
             or _first_text(page, TITLE_SELECTORS, timeout=1000) or _title_from_document(page)
             or fallback_title or "Job Opportunity")
    company = ld.get("company") or _first_text(page, COMPANY_SELECTORS, timeout=800) or _company_from_url(url)
    description = ld.get("description") or ""
    if len(description) < 200:
        description = _clean_text(_first_text(page, DESCRIPTION_SELECTORS, min_len=150, timeout=2500))
    if len(description) < 150:
        try:
            description = _clean_text(page.inner_text("body"))
        except Exception:
            description = ""
    if len(description) < 100:
        return None
    return {
        "title": re.sub(r"\s+", " ", title)[:150],
        "company": re.sub(r"\s+", " ", company.split("\n")[0])[:80] or "Unknown",
        "city": ld.get("city") or "",
        "description": description,
        "date_posted": ld.get("date_posted", ""),
        "location": ld.get("location", ""),
        "company_from_ld": bool(ld.get("company")),
        "url": page.url if ("jobListing.htm" in url or "/rc/clk" in url) else url,
    }


CITY_RE = re.compile(r"^(t[üu]rkiye|turkey|remote|uzaktan|hibrit|hybrid\w*|i̇stanbul|istanbul|ankara|bursa|kocaeli|"
                     r"izmit|gebze|bal[ıi]kesir|band[ıi]rma|eski[şs]ehir|k[üu]tahya|izmir|i̇zmir|antalya|adana|konya|"
                     r"kayseri|gaziantep|mersin|manisa|denizli|tekirda[gğ]|sakarya)\b,?", re.I)
NOT_COMPANY_RE = re.compile(r"\d|₺|\btl\b|eur|remote|uzaktan|hybrid|hibrit|tam zamanl|yar[ıi] zamanl|mandatory|advanced|"
                            r"proficiency|native|fluent|english|new$|yeni$|apply|easy apply|promoted|ago$|days?$|g[üu]n [öo]nce",
                            re.I)


def _job_from_card(cand: dict) -> dict:
    """Detay sayfası açılamadığında arama kartındaki bilgiyle iş kaydı (başlık/şirket/şehir)."""
    lines = [l.strip() for l in (cand.get("card") or "").split("\n") if l.strip()]
    title = cand["title"] if cand["title"].lower() not in GENERIC_TITLES else (lines[0] if lines else "Job Opportunity")
    city = next((l.rstrip(",") for l in lines[1:6] if CITY_RE.search(l)), "")
    company = next((l for l in lines[1:4] if l != title and not l.endswith(",") and not CITY_RE.search(l)
                    and not NOT_COMPANY_RE.search(l)), "Unknown")
    return {"title": title[:150], "company": company[:80], "city": city[:60],
            "description": "\n".join(lines)[:1500], "date_posted": "", "card_only": True, "url": cand["url"]}


# ---------------------------------------------------------------------------
# HTTP modu: sunucuda hazır HTML veren ama tarayıcı otomasyonuna "basılı tut" doğrulaması gösteren siteler
# (Kariyer.net). Sayfalar düz HTTP ile, insan hızında (istekler arası birkaç saniye) okunur. Doğrulama/CAPTCHA
# çözülmez: site HTTP'de de engellerse o site o gün atlanır ve sağlık raporunda "engel" görünür.
# ---------------------------------------------------------------------------
HTTP_SITES = {
    # site: (ilan linki kalıbı, sayfa parametresi)
    "kariyer.net": (r'href="(/is-ilani/[^"#?]+-\d{5,})"', "cp"),
}
HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/131.0 Safari/537.36", "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"}
HTTP_DELAY = (2.5, 5.0)


def _http_get(url: str) -> str:
    import requests  # yalnızca HTTP modunda
    time.sleep(random.uniform(*HTTP_DELAY))
    r = requests.get(url, headers=HTTP_HEADERS, timeout=25)
    if r.status_code in (403, 429) or BLOCK_MARKERS.search(r.text[:3000]):
        raise BlockedPage(url)
    r.raise_for_status()
    return r.text


def _html_text(fragment: str) -> str:
    fragment = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", fragment)
    return _strip_html(fragment)


def http_search_cards(url: str, site: str) -> list:
    """Arama sayfasındaki ilan linkleri + kart metni (konum/şirket kartta yazar)."""
    pattern, _ = HTTP_SITES[site]
    html = _http_get(url)[:2_000_000]  # güvenlik: dev sayfayla regex yavaşlatmasını önle
    out, seen = [], set()
    for m in re.finditer(r"(?is)<a\b([^>]*)>(.*?)</a>", html):
        href = re.search(pattern, m.group(0))
        if not href:
            continue
        full = urljoin(url, href.group(1))
        if full in seen:
            continue
        seen.add(full)
        # Kartın her HTML öğesi ayrı satır: başlık / şirket / şehir / çalışma şekli birbirine karışmasın.
        inner = re.sub(r"(?is)<(script|style|svg)\b.*?</\1>", " ", m.group(2))
        chunks = [html_lib.unescape(t).strip() for t in re.split(r"<[^>]+>", inner)]
        chunks = [c for c in chunks if c and not CARD_ICON_WORDS.fullmatch(c)]
        card = "\n".join(dict.fromkeys(chunks))
        out.append({"url": full, "title": chunks[0] if chunks else "", "card": card[:800]})
    return out


# Kariyer.net kartındaki ikon adları (Material Icons metin olarak gelir): kart metnine karışmasın.
CARD_ICON_WORDS = re.compile(r"accessible|update|bookmark\w*|favorite\w*|location_on|schedule|work_outline|"
                             r"keyboard_arrow_\w+|clear|search|star\w*|verified", re.I)


def http_read_detail(url: str, card: str = "") -> dict | None:
    """İlan detayı (Kariyer.net): başlık <title>'dan, şirket meta açıklamasından, metin İş Tanımı/Nitelikler'den."""
    html = _http_get(url)
    title_m = re.search(r"(?is)<title[^>]*>(.*?)</title>", html)
    raw_title = html_lib.unescape(title_m.group(1)).strip() if title_m else ""
    meta = re.search(r'(?is)<meta[^>]+name="description"[^>]+content="([^"]+)"', html)
    meta = html_lib.unescape(meta.group(1)) if meta else ""
    cm = re.search(r"Kariyer\.net'teki (.+?) firmasına ait (.+?) iş ilanını", meta)
    company = cm.group(1).strip() if cm else ""
    title = cm.group(2).strip() if cm else re.sub(r"\s+İş İlanı.*$", "", raw_title)
    if company and title.startswith(company):
        title = title[len(company):].strip()
    body = _html_text(html)
    start = min([i for i in (body.find("GENEL NİTELİKLER"), body.find("İŞ TANIMI"), body.find("Genel Nitelikler"),
                             body.find("İş Tanımı")) if i >= 0] or [0])
    description = body[start:start + 5000].strip()
    if len(description) < 100:
        return None
    lines = [l.strip() for l in (card or "").split("\n") if l.strip()]
    city = next((l for l in lines if CITY_RE.search(l)), "")
    return {"title": title[:150] or (lines[0] if lines else "Job Opportunity"), "company": company[:80] or "Unknown",
            "city": city[:60], "location": city, "description": description, "date_posted": "",
            "company_from_ld": bool(company), "url": url}


# ---------------------------------------------------------------------------
# Site tablosu
# ---------------------------------------------------------------------------
CARD_SELECTORS = {
    "linkedin.com": "a.base-card__full-link, a[href*='/jobs/view/']",
    "indeed.com": "a[data-jk], a.jcs-JobTitle, a[href*='jk=']",
    "glassdoor.com": "a[href*='jobListing.htm'], a[data-test='job-title'], a[href*='/job-listing/']",
    "techcareer.net": "a[href*='/jobs/detail/']",
    "yenibiris.com": "a[href*='/is-ilani/']",
    # 14.12.2026'da eklenen genç yetenek / ilan siteleri (Alperen'in listesi)
    "toptalent.co": "a[href]",
    "youthall.com": "a[href*='youthall.com/tr/'], a[href^='/tr/']",
    "anbeankampus.co": "a[href]",
    "coderspace.io": "a[href*='/etkinlikler/']",
    "abprojeyonetimi.com": "article a[href], h2 a[href], h3 a[href]",
}
# Linki olmayan, ilanı kartta gösteren siteler: kart metninden iş kaydı üretilir.
CARD_MODE = {}
# Detay URL'si bu kalıba uymalı (menü/kategori linklerini ilan sanmamak için).
DETAIL_URL_RE = {
    "linkedin.com": r"/jobs/view/", "glassdoor.com": r"jobListing\.htm|/job-listing/",
    "indeed.com": r"/rc/clk|/viewjob|/pagead/clk", "techcareer.net": r"/jobs/detail/.+-\d{5,}",
    "yenibiris.com": r"/is-ilani/.",
    "toptalent.co": r"toptalent\.co/[a-z0-9-]+-\d{5,}/?$",
    "youthall.com": r"youthall\.com/tr/(?!is-ilanlari|etkinlik|rehber|sirketler|okullar|maaslar|ayricalik|araclar|youth-awards)[^/]+/[^/]+_\d+/?$",
    "anbeankampus.co": r"anbeankampus\.co/(?!ilanlar|blog|etkinlikler|kategori|etiket|hakkimizda|iletisim)[a-z0-9-]+/[a-z0-9-]+/?$",
    "coderspace.io": r"coderspace\.io/etkinlikler/[^/?#]+/?$",
    "abprojeyonetimi.com": r"abprojeyonetimi\.com/(?!kategori|etiket|page|author|iletisim|hakkimizda)[a-z0-9-]{12,}/?$",
}
# Ağır SPA siteleri: kartların yüklenmesini daha uzun bekle.
SLOW_SITES = ("glassdoor", "techcareer", "yenibiris", "toptalent", "youthall", "anbeankampus", "coderspace",
              "abprojeyonetimi")
# Sayfalama yöntemi (13.12.2026'da canlı test edildi):
#   ("param", anahtar, 2.sayfa değeri, adım) | ("click", buton seçici) | ("linkedin",) | ("none",)
PAGINATION = {
    "linkedin.com": ("linkedin",),                   # guest API, sayfa başına 10 ilan (start=0,10,20...)
    "glassdoor.com": ("click", "button[data-test='load-more']"),
    "techcareer.net": ("param", "jobs[page]", 2, 1),
    "yenibiris.com": ("param", "page", 2, 1),
    "indeed.com": ("none",),        # 2. sayfa giriş istiyor (secure.indeed.com/auth)
    "youthall.com": ("param", "page", 2, 1),
    "abprojeyonetimi.com": ("none",),
    "coderspace.io": ("none",),
}
NEXT_BUTTONS = ["a[rel='next']", "a[data-testid='pagination-page-next']", "[data-test='pagination-next']",
                "a[aria-label*='next page' i]", "button[aria-label*='next page' i]", "button:has-text('Load more')",
                "button:has-text('Show more jobs')", "button:has-text('Daha Fazla')", "button:has-text('Daha fazla')",
                "button:has-text('Sonraki')", "a:has-text('Sonraki')", "button:has-text('Devamını Gör')",
                # şirket kariyer altyapıları (Workday, Phenom, SuccessFactors, Radancy, Oracle HCM, Eightfold)
                "button[aria-label='next' i]", "a[aria-label='View next page' i]", "a[title*='next page' i]",
                "a.paginationItemLast", "a.next", "button:has-text('Show More Results')",
                "button:has-text('Show more')", "button:has-text('More jobs')", "button:has-text('Load More Jobs')"]

# ---------------------------------------------------------------------------
# Şirket kariyer sayfaları (company_sites.py): site başına seçici yerine genel ilan-linki kalıbı.
# Yaygın altyapıların ilan URL'leri: Workday /job/..., Oracle HCM /requisitions/preview/123,
# Taleo jobdetail.ftl?job=, Eightfold /careers/job/123, SmartRecruiters /Firma/123456,
# Greenhouse /jobs/123, Lever/Ashby /firma/<uuid>, Phenom/Radancy/SuccessFactors /job/<slug>/123
# ---------------------------------------------------------------------------
GENERIC_JOB_URL_RE = re.compile(r"""
    /jobs?/(?:[\w%.-]+/){0,3}[^/?#]*\d{4,}
  | /job/[^/?#]{8,}
  | /requisitions/preview/\d+
  | /job-invite/\d+
  | jobdetail\.ftl\?job=
  | /JobDetail/
  | /careers/job/\d+
  | /(?:positions?|vacanc(?:y|ies)|openings?|opportunit(?:y|ies)|postings?|offers?|oferta|oferty-pracy|praca|
       job-offers?|job-details?|career/job|stellen)/[^/?#]*\d{3,}
  | /(?:position|vacancy|job-offer|oferta-pracy|oferta|vacancies)/[a-z0-9-]{12,}
  | [?&](?:jobid|job_id|gh_jid|jobreqid|reqid|requisitionid|ajid)=\w{3,}
  | jobs\.ashbyhq\.com/[^/]+/[0-9a-f-]{20,}
  | jobs\.lever\.co/[^/]+/[0-9a-f-]{20,}
  | smartrecruiters\.com/[^/]+/\d{6,}
  | greenhouse\.io/[^?#]*jobs/\d+
  | /(?:ilan|ilanlar|is-ilani|is-ilanlari|pozisyon|pozisyonlar|acik-pozisyon(?:lar)?|kariyer-firsatlari|
       is-firsatlari|is-basvurusu|ilan-detay|job-detail)/[^/?#]{6,}
  | [?&](?:ilanid|ilan_id|positionid|pozisyonid|advertid)=\w{2,}
""", re.I | re.X)
GENERIC_SKIP_RE = re.compile(r"/(search|search-jobs|results|login|sign-?in|register|alerts?|saved|talent-?community|"
                             r"privacy|cookies?|benefits|faq|blog|news|events?|students|locations?|teams?)/?$", re.I)

from location_filter import ALLOWED_RE, FOREIGN_RE, OTHER_TR_CITY_RE, REMOTE_RE, TURKEY_RE  # noqa: E402


# Türk işe alım sistemlerinin ilan detay linkleri (13.12.2026'da kariyer sayfalarından derlendi):
# Koç kockariyerim /jobAd/<slug>/<uuid>, şirket sayfalarından Kariyer.net / LinkedIn ilanlarına linkler, "advert" ATS'leri.
TR_JOB_URL_RE = re.compile(r"/jobad/[^/?#]+/[0-9a-f-]{8,}|kariyer\.net/is-ilani/[^/?#]+-\d{5,}|"
                           r"linkedin\.com/jobs/view/[^/?#]*\d{6,}|/advert(?:-detail|s)?/[\w-]{3,}|"
                           r"/ilan-detay\w*/|/position-detail/|/job-posting/[\w-]{4,}", re.I)
# Sayfada ilan yoksa bir kez tıklanacak "ilan listesi" linki (metin ya da adres).
LISTING_TEXT_RE = re.compile(r"i[şs] ilan|a[çc][ıi]k pozisyon|t[üu]m ilan|kariyer f[ıi]rsat|i[şs] f[ıi]rsat|"
                             r"ilanlar[ıi]m[ıi]z|open (positions|roles)|job openings|view (all )?jobs|see (all )?jobs|"
                             r"search jobs|current openings|join us|bize kat[ıi]l|ekibimize kat[ıi]l", re.I)
LISTING_HREF_RE = re.compile(r"advert-list|jobad/list|acik-pozisyon|is-ilan|ilanlar|open-positions|job-openings|"
                             r"/search/\?q=|search-jobs|/jobs/?$|/jobs\?|jobs\.lever\.co/[^/]+/?(\?|$)|"
                             r"boards\.greenhouse\.io/[^/]+/?$|apply\.workable\.com/[^/]+/?$|myworkdayjobs\.com/", re.I)


# Kariyer.net'te yalnızca şirkete ait ilan listesi (firma profili, -is-ilanlari-c123, fpi=/ckw= filtresi) izlenir.
KARIYER_COMPANY_LIST_RE = re.compile(r"firma-profil|-is-ilanlari-c\d+|[?&](fpi|ckw|cid)=", re.I)


def safe_goto(page, url: str, timeout: int = 40000):
    """page.goto; sayfa kendi kendine yönlenince ("interrupted by another navigation") hata yerine yeni sayfayı bekler."""
    try:
        page.goto(url, timeout=timeout, wait_until="domcontentloaded")
    except Exception as e:
        if "interrupted by another navigation" not in str(e) and "ERR_ABORTED" not in str(e):
            raise
        page.wait_for_load_state("domcontentloaded", timeout=timeout)
        if page.url in ("", "about:blank"):
            raise


# --- Güvenlik: hangi linklere gidilebilir --------------------------------------------------------
# Bilinen işe alım altyapıları: şirket sayfası bunları iframe ile gömebilir.
ATS_HOSTS = ("greenhouse.io", "lever.co", "ashbyhq.com", "smartrecruiters.com", "myworkdayjobs.com", "workable.com",
             "successfactors.com", "successfactors.eu", "sapsf.com", "sapsf.eu", "oraclecloud.com", "taleo.net",
             "eightfold.ai", "teamtailor.com", "recruitee.com", "personio.de", "personio.com", "breezy.hr",
             "icims.com", "jobvite.com", "phenompeople.com", "kariyer.net", "linkedin.com", "kockariyerim.com")
MAX_LINKS_PER_PAGE = 500  # bir arama sayfası (tüm alt sayfalarıyla) en fazla bu kadar link; hafıza şişirmeyi önler


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _site_root(host: str) -> str:
    """Kaba kayıtlı alan adı: kariyer.koc.com.tr → koc.com.tr, jobs.example.com → example.com."""
    parts = host.split(".")
    n = 3 if len(parts) >= 3 and parts[-2] in ("com", "co", "org", "net", "gov", "edu", "gen", "biz", "av", "bel") else 2
    return ".".join(parts[-n:])


def unsafe_url(url: str) -> bool:
    """IP adresi, localhost, iç ağ ya da http(s) dışı adresler: SSRF / iç ağa erişim girişimi sayılır."""
    if not url.lower().startswith(("http://", "https://")):
        return True
    host = _host(url)
    if not host or host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return True
    if re.fullmatch(r"[\d.]+|\[?[0-9a-f:]+\]?", host):  # IPv4 / IPv6 literal
        return True
    return False


def same_site_or_ats(url: str, page_url: str) -> bool:
    host = _host(url)
    return _site_root(host) == _site_root(_host(page_url)) or host.endswith(ATS_HOSTS)


def generic_job_link(url: str) -> bool:
    """Şirket kariyer sayfasındaki bir link ilan detayına mı gidiyor?"""
    if TR_JOB_URL_RE.search(url):
        return True
    return bool(GENERIC_JOB_URL_RE.search(url)) and not GENERIC_SKIP_RE.search(urlsplit(url).path)


def find_listing_link(anchors: list, current: str) -> str:
    """[(href, metin)] içinden ilan listesine giden en iyi link (yoksa boş)."""
    host = urlsplit(current).netloc
    best, best_score = "", 0
    for href, text in anchors:
        if not href or unsafe_url(href) or href.split("#")[0].rstrip("/") == current.split("#")[0].rstrip("/"):
            continue
        if re.search(r"linkedin|facebook|instagram|twitter|youtube|login|giris|uye-ol|apex/f\?p=\d+:login", href, re.I):
            continue
        if "kariyer.net" in href and not KARIYER_COMPANY_LIST_RE.search(href):
            continue  # Kariyer.net'in genel ilan listesi: o şirketin değil, herkesin ilanları
        score = 2 * bool(LISTING_HREF_RE.search(href)) + 2 * bool(LISTING_TEXT_RE.search(text or ""))
        if score and urlsplit(href).netloc == host:
            score += 1
        if score > best_score:
            best, best_score = href, score
    return best


def _turkey_evidence(text: str) -> bool:
    return bool(TURKEY_RE.search(text) or ALLOWED_RE.search(text) or OTHER_TR_CITY_RE.search(text))


def card_abroad(card: str) -> bool:
    """Arama kartı açıkça yurt dışında bir yer söylüyor ve Türkiye'den hiç bahsetmiyorsa True."""
    return bool(card) and not _turkey_evidence(card) and bool(FOREIGN_RE.search(card))


def in_turkey(detail: dict, card: str = "") -> bool:
    """Konum kapısı (şirket sayfaları): ilan açıkça yurt dışındaysa False.

    Listedeki şirketlerin çoğu Türk şirketi ve ilanlarında "Türkiye" yazmaz; bu yüzden kanıt aranmaz,
    yalnızca açık yurt dışı konum (ör. global kariyer sayfasındaki "Berlin, Germany") elenir.
    Şehir uygunluğu (İstanbul/Kocaeli/...) ayrıca location_filter'da kontrol edilir.
    """
    loc = f"{detail.get('location') or ''}\n{detail.get('city') or ''}\n{card}"
    if _turkey_evidence(loc) or REMOTE_RE.search(loc):
        return True
    return not FOREIGN_RE.search(loc)


JUNK_URL_PARTS = ["/login", "/register", "/signup", "/sign-in", "/employer", "/uye-ol", "/giris", "mailto:", "javascript:"]

CARD_JS = """els => els.map(e => {
  const c = e.closest('li, article, tr, [class*="card" i], [class*="offer" i], [data-test*="offer"], [class*="job-item" i], [class*="result" i]') || e.parentElement;
  return [e.getAttribute('href'), (e.innerText || e.getAttribute('aria-label') || '').trim(), ((c && c.innerText) || '').trim().slice(0, 800)];
})"""


def _lookup(table: dict, url: str):
    return next((v for k, v in table.items() if k in url), None)

# ==========================================
# 📋 ARAMA LİNKLERİ (Türkiye) — anahtar kelimelerden üretilir
# ==========================================
# Klasör -> anahtar kelimeler (İngilizce + Türkçe). Yeni kelime eklemek için listeye yazman yeterli.
SEARCH_FOLDERS = {
    "english": ["english", "ingilizce"],
    "analyst": ["analyst", "analist"],
    "compliance": ["compliance", "uyum"],
    "risk": ["risk"],
    "data": ["data analyst", "veri"],
    "quality": ["quality", "kalite"],
    "process": ["process", "süreç"],
    "automation": ["automation", "otomasyon"],
    "operations": ["operations", "operasyon"],
    "audit": ["audit", "denetim", "iç kontrol"],
    "reporting": ["reporting", "raporlama"],
    "excel": ["excel"],
    "junior": ["junior", "uzman yardımcısı"],
    "programmer": ["python", "yazılım"],
}
TECH_FOLDERS = {"data", "automation", "programmer", "analyst"}  # Techcareer yalnızca teknik aramalarda
# Kariyer.net il kodları (13.12.2026 canlı doğrulandı): 34 İstanbul Avrupa, 82 İstanbul Anadolu, 6 Ankara,
# 16 Bursa, 41 Kocaeli, 10 Balıkesir, 26 Eskişehir, 43 Kütahya
KARIYER_CITIES = "34,82,6,16,41,10,26,43"
LINKEDIN_TURKEY = "102105699"


def _glassdoor(kw: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", kw.lower()).strip("-")
    return f"https://www.glassdoor.com/Job/turkey-{slug}-jobs-SRCH_IL.0,6_IN238_KO7,{7 + len(slug)}.htm?fromAge=14"


def build_search_links() -> dict:
    out = {}
    for folder, kws in SEARCH_FOLDERS.items():
        urls = []
        for kw in kws:
            q = quote_plus(kw)
            urls.append(f"https://www.kariyer.net/is-ilanlari?ct={KARIYER_CITIES}&kw={q}")
            urls.append(f"https://www.linkedin.com/jobs/search/?keywords={q}&geoId={LINKEDIN_TURKEY}&f_E=2%2C3&sortBy=DD")
            urls.append(f"https://tr.indeed.com/jobs?q={q}&l=T%C3%BCrkiye&fromage=14")
            if kw.isascii():
                urls.append(_glassdoor(kw))
            if folder in TECH_FOLDERS:
                urls.append(f"https://www.techcareer.net/jobs?q={q}")
        out[folder] = urls
    out["last_24_hours"] = [
        f"https://www.linkedin.com/jobs/search/?geoId={LINKEDIN_TURKEY}&f_E=2%2C3&f_TPR=r86400&sortBy=DD",
        f"https://www.linkedin.com/jobs/search/?geoId={LINKEDIN_TURKEY}&f_TPR=r86400&f_WT=2&sortBy=DD",  # remote
    ]
    # Alperen'in eklediği siteler (14.12.2026). Şehir/kıdem/staj filtresi ilan bazında yine uygulanır.
    out["boards"] = [
        "https://toptalent.co/is-ilanlari",
        *[f"https://toptalent.co/is-ilanlari/{c}-is-ilanlari" for c in
          ("istanbul-avrupa", "istanbul-anadolu", "ankara", "bursa", "kocaeli", "yeni-mezun", "uzman")],
        "https://www.youthall.com/tr/is-ilanlari/?order=1",
        "https://anbeankampus.co/ilanlar/",
        "https://anbeankampus.co/ilanlar/mt-programi/",
        "https://coderspace.io/etkinlikler",
        "https://www.abprojeyonetimi.com/kategori/is-ilanlari/",
        "https://www.techcareer.net/jobs",
        # LinkedIn: "türkiye" araması, maaş filtresiyle (misafir API'si filtreyi taşır)
        "https://www.linkedin.com/jobs/search/?keywords=t%C3%BCrkiye&f_SAL=f_SA_id_225001%3A272001%24f_SA_id_227001"
        "%3A276001%2C277001%2C278001%24f_SA_id_226001%3A272015&sortBy=DD",
        "https://www.linkedin.com/jobs/search/?keywords=t%C3%BCrkiye&geoId=101950005&f_SAL=f_SA_id_225001%3A1621001"
        "%2C296001%2C272001%24f_SA_id_227001%3A276001%2C277001%2C278001%24f_SA_id_226001%3A272015&sortBy=DD",
    ]
    return out


ALL_JOB_LINKS = build_search_links()

ALL_JOB_LINKS["companies"] = [url for _, url in COMPANY_CAREER_SITES]


class JobScraper:
    def __init__(self, state, prefilter=None, folders=None, sites=None, deadline=None,
                 max_per_page=MAX_JOBS_PER_SITE, use_cursor=True):
        self.state = state
        self.prefilter = prefilter or (lambda title: "")
        self.deadline = deadline
        self.max_per_page = max_per_page
        self.use_cursor = use_cursor and not folders and not sites
        self.stats = defaultdict(lambda: {"pages": 0, "cards": 0, "new": 0, "prefiltered": 0, "jobs": 0,
                                          "card_only": 0, "blocked": 0, "errors": 0, "abroad": 0, "city": 0})
        self.blocked_streak = defaultdict(int)
        self.http_blocked = set()  # bu çalışmada doğrulama isteyen HTTP siteleri (tekrar denenmez)
        self.stopped_early = False
        self.plan = self._build_plan(folders, sites)

    @staticmethod
    def _build_plan(folders, sites) -> list:
        """Word dosyasındaki sırayla (klasör, url) listesi; tekrar eden arama linki bir kez."""
        seen, plan = set(), []
        for folder, urls in ALL_JOB_LINKS.items():
            if folders and folder not in folders:
                continue
            for u in urls:
                explicitly = sites and any(s in u for s in sites)
                if sites and not explicitly:
                    continue
                if any(d in u for d in DISABLED_SITES) and not explicitly:
                    continue
                if u not in seen:
                    seen.add(u)
                    plan.append((folder, u))
        return plan

    def _time_left(self) -> bool:
        if self.deadline is not None and time.monotonic() >= self.deadline:
            self.stopped_early = True
            return False
        return True

    # ------------------------------------------------------------------
    def _goto_search(self, page, url: str, page_url: str) -> bool:
        safe_goto(page, url)
        time.sleep(1.0)
        if not _wait_challenge(page):
            return False
        _handle_modals(page)
        sel = _lookup(CARD_MODE, page_url) or _lookup(CARD_SELECTORS, page_url)
        if sel:
            try:
                page.wait_for_selector(sel, timeout=15000 if any(s in page_url for s in SLOW_SITES) else 6000)
            except Exception:
                pass
            return True
        # Şirket kariyer sayfası (genel mod): çoğu SPA, ilan linklerini birkaç saniye sonra çizer.
        try:
            page.wait_for_load_state("networkidle", timeout=12000)
        except Exception:
            pass
        end = time.monotonic() + 10
        while time.monotonic() < end:
            try:
                hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
            except Exception:
                break
            if any(generic_job_link(h or "") for h in hrefs):
                break
            time.sleep(1.0)
        return True

    def _grab(self, page, ctx) -> tuple:
        """Ekrandaki kartları topla. (yeni_link, yeni_görülmemiş) sayısı döner."""
        new_keys = new_unseen = 0
        generic = ctx.get("generic")
        # Genel modda iframe'lere de bak: bazı şirketler ilan listesini gömülü ATS (Greenhouse vb.) ile gösterir.
        frames = page.frames if generic else [page.main_frame]
        for frame in frames:
            try:
                items = frame.eval_on_selector_all(ctx["sel"], CARD_JS)
                base = frame.url or page.url
            except Exception:
                continue
            main = frame is page.main_frame
            for href, text, card in items[:MAX_LINKS_PER_PAGE * 3]:
                if not href or href.startswith(("javascript:", "mailto:", "tel:", "#")):
                    continue
                full = urljoin(base, href.replace("&amp;", "&"))  # göreli linkler de (Google: "jobs/results/..")
                if unsafe_url(full):
                    continue
                # Reklam/üçüncü taraf iframe'lerindeki yabancı linkler sahte ilan (phishing) olabilir.
                if generic and not main and not same_site_or_ats(full, page.url):
                    continue
                if len(ctx["local"]) >= MAX_LINKS_PER_PAGE:
                    break
                if any(j in full for j in JUNK_URL_PARTS) or (ctx["must"] and not re.search(ctx["must"], full)):
                    continue
                if generic and not generic_job_link(full):
                    continue
                key = canonical_url(full)
                if key == ctx["page_key"] or key in ctx["local"] or len(key) < 15:
                    continue
                ctx["local"].add(key)
                ctx["st"]["cards"] += 1
                new_keys += 1
                if self.state.is_seen(full):
                    continue
                title = (text or "").split("\n")[0].strip()
                if len(title) < 3 or title.lower() in GENERIC_TITLES:
                    title = card.split("\n")[0].strip() if card else ""
                ctx["out"].append({"url": full, "title": title or "Job Opportunity", "card": card})
                new_unseen += 1
        return new_keys, new_unseen

    def _scroll_grab(self, page, ctx, scrolls: int = 8) -> tuple:
        """Kaydırırken her adımda topla (kaydırdıkça eski kartı silen listeler için)."""
        k = u = 0
        for _ in range(scrolls):
            a, b = self._grab(page, ctx)
            k, u = k + a, u + b
            try:
                page.mouse.wheel(0, 1800)
            except Exception:
                break
            time.sleep(0.45)
        a, b = self._grab(page, ctx)
        return k + a, u + b

    def _next_page(self, page, page_url: str, n: int) -> bool:
        """n. sayfaya geç (URL parametresi, LinkedIn guest API ya da 'sonraki/daha fazla' butonu)."""
        mode = _lookup(PAGINATION, page_url) or ("click", None)
        if mode[0] == "none":
            return False
        if mode[0] == "linkedin":
            return self._goto_search(page, linkedin_guest_search_url(page_url, 10 * (n - 1)), page_url)
        if mode[0] == "param":
            _, key, first, step = mode
            return self._goto_search(page, set_query_param(page_url, key, first + (n - 2) * step), page_url)
        for sel in ([mode[1]] if mode[1] else NEXT_BUTTONS):
            try:
                btn = page.locator(sel).first
                if btn.is_visible(timeout=400):
                    btn.click(timeout=4000)
                    time.sleep(2.5)
                    return _wait_challenge(page)
            except Exception:
                continue
        return False

    def _collect_http(self, page_url: str, site: str, st: dict) -> list:
        """HTTP modundaki sitelerde (Kariyer.net) arama sonuçlarını sayfa sayfa düz HTTP ile topla."""
        _, page_key = HTTP_SITES[site]
        out, local, seen_streak = [], set(), 0
        if site in self.http_blocked:
            st["blocked"] += 1
            return out
        for n in range(1, MAX_PAGES + 1):
            if not self._time_left():
                break
            url = page_url if n == 1 else set_query_param(page_url, page_key, n)
            try:
                cards = http_search_cards(url, site)
            except BlockedPage:
                st["blocked"] += 1
                self.http_blocked.add(site)
                print(f"      🛡️ [{site_label(page_url)}] site doğrulama istedi; bu çalışmada atlanıyor (çözülmez).")
                break
            fresh = [c for c in cards if canonical_url(c["url"]) not in local]
            if not fresh:
                break
            new_unseen = 0
            for c in fresh:
                local.add(canonical_url(c["url"]))
                st["cards"] += 1
                if not self.state.is_seen(c["url"]):
                    c["http"] = site
                    out.append(c)
                    new_unseen += 1
            seen_streak = 0 if new_unseen else seen_streak + 1
            if seen_streak >= STOP_AFTER_SEEN_PAGES:
                break
            if n > 1:
                st["pages"] += 1
        if len(local) > 0:
            print(f"      📄 [{site_label(page_url)}] {len(local)} ilan linki (HTTP).")
        return out

    def _collect_candidates(self, page, page_url: str) -> list:
        label = site_label(page_url)
        st = self.stats[label]
        http_site = _lookup({k: k for k in HTTP_SITES}, page_url)
        if http_site:
            return self._collect_http(page_url, http_site, st)
        first = linkedin_guest_search_url(page_url, 0) if "linkedin.com" in page_url else page_url
        if not self._goto_search(page, first, page_url):
            st["blocked"] += 1
            print(f"      🛡️ [{label}] arama sayfası doğrulamayı geçemedi.")
            return []

        card_mode = _lookup(CARD_MODE, page_url)
        if card_mode:
            _scroll_page(page)
            texts = page.eval_on_selector_all(card_mode, "els => els.map(e => e.innerText.trim().slice(0, 1500))")
            out = []
            for t in texts:
                title = t.split("\n")[0].strip()
                url = f"{page_url}#{re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:80]}"
                st["cards"] += 1
                if not self.state.is_seen(url):
                    out.append({"url": url, "title": title, "card": t, "card_mode": True})
            return out

        sel = _lookup(CARD_SELECTORS, page_url)
        ctx = {"sel": sel or "a[href]", "must": _lookup(DETAIL_URL_RE, page_url) if sel else None,
               "generic": not sel, "page_key": canonical_url(page_url), "local": set(), "out": [], "st": st}
        new_keys, new_unseen = self._scroll_grab(page, ctx)
        if not new_keys and sel and page_url in COMPANY_BY_URL:  # site yapısı değişmiş olabilir: genel algılayıcıyla dene
            ctx.update(sel="a[href]", must=None, generic=True)
            new_keys, new_unseen = self._grab(page, ctx)
        visited = {canonical_url(page.url)}
        for _hop in range(2):  # kariyer tanıtım sayfası → "Join us" → "Open Positions" (Lever) gibi en fazla 2 adım
            if new_keys or not ctx["generic"]:
                break
            try:
                anchors = page.eval_on_selector_all(
                    "a[href]", "els => els.map(e => [e.href, (e.innerText || e.title || '').trim().slice(0, 80)])")
            except Exception:
                anchors = []
            anchors = [(h, t) for h, t in anchors if canonical_url(h or "") not in visited]
            target = find_listing_link(anchors, page.url)
            if not target or not self._goto_search(page, target, target):
                break
            visited.add(canonical_url(target))
            ctx["page_key"] = canonical_url(target)
            new_keys, new_unseen = self._scroll_grab(page, ctx)
            if new_keys:
                print(f"      ↪️ [{label}] ilan listesine geçildi: {target[:90]}")
        pages, seen_streak = 1, (0 if new_unseen else 1)
        # Sayfa sayfa ilerle: yeni ilan çıkmayınca, üst üste N sayfa tamamen görülmüşse
        # (önceki günlerde taranmış) ya da MAX_PAGES'e ulaşınca dur.
        max_pages = (LINKEDIN_MAX_PAGES if "linkedin.com" in page_url
                     else COMPANY_MAX_PAGES if page_url in COMPANY_BY_URL else MAX_PAGES)
        while new_keys and pages < max_pages and seen_streak < STOP_AFTER_SEEN_PAGES and self._time_left():
            try:
                if not self._next_page(page, page_url, pages + 1):
                    break
            except Exception:
                break
            pages += 1
            new_keys, new_unseen = self._scroll_grab(page, ctx, scrolls=5)
            seen_streak = 0 if new_unseen else seen_streak + 1
            time.sleep(random.uniform(0.6, 1.4))
        st["pages"] += pages - 1
        if pages > 1:
            print(f"      📄 [{label}] {pages} sayfa tarandı, {len(ctx['local'])} ilan linki.")
        return ctx["out"]

    def _scrape_search_page(self, page, page_url: str, folder: str):
        label = site_label(page_url)
        st = self.stats[label]
        st["pages"] += 1
        try:
            candidates = self._collect_candidates(page, page_url)
        except Exception as e:
            st["errors"] += 1
            print(f"      ⚠️ [{label}] arama sayfası açılamadı: {str(e).splitlines()[0][:120]}")
            return

        is_company = page_url in COMPANY_BY_URL
        known_company = COMPANY_BY_URL.get(page_url, "")
        fresh = []
        for cand in candidates:
            reason = self.prefilter(cand["title"])
            if reason:
                st["prefiltered"] += 1
                self.state.mark_seen(cand["url"])
            elif is_company and card_abroad(cand.get("card", "")):
                st["abroad"] += 1  # kariyer sayfası dünya geneli ilan gösteriyor: detayı açmadan geç
                self.state.mark_seen(cand["url"])
            elif card_wrong_city(cand.get("card", "")):
                st["city"] += 1  # kart Varşova dışı bir şehir gösteriyor (remote değil): detayı açmadan geç
                self.state.mark_seen(cand["url"])
            else:
                fresh.append(cand)
        if self.max_per_page:
            fresh = fresh[: self.max_per_page]
        st["new"] += len(fresh)
        print(f"      📍 [{label}] {len(candidates)} yeni ilan, {len(candidates) - len(fresh)} başlıktan/şehirden "
              f"elendi, {len(fresh)} incelenecek.")

        for cand in fresh:
            if not self._time_left():
                return
            detail = None
            if "kariyer.net/is-ilani/" in cand["url"]:
                cand["http"] = "kariyer.net"  # şirket sayfasından Kariyer.net ilanına link: HTTP ile oku
            if cand.get("card_mode"):
                detail = _job_from_card(cand)
                detail["card_only"] = False  # bu sitede ilanın tamamı kartta
            elif self.blocked_streak[label] >= (1 if cand.get("http") else 3):
                # site bu çalışmada detayları engelliyor: kart bilgisiyle devam (HTTP sitelerinde ilk engelde,
                # doğrulama sayfasını tekrar tekrar tetiklememek için)
                detail = _job_from_card(cand)
            else:
                try:
                    if cand.get("http"):  # Kariyer.net: düz HTTP, insan hızında (_http_get kendi bekler)
                        detail = http_read_detail(cand["url"], cand.get("card", ""))
                    else:
                        detail = _read_detail(page, cand["url"], cand["title"])
                    self.blocked_streak[label] = 0
                except BlockedPage:
                    self.blocked_streak[label] += 1
                    st["blocked"] += 1
                    detail = _job_from_card(cand)
                    if self.blocked_streak[label] == (1 if cand.get("http") else 3):
                        print(f"      🛡️ [{label}] detay sayfaları engelli; bu çalışmada kart bilgisi kullanılacak.")
                except Exception:
                    st["errors"] += 1
                    detail = _job_from_card(cand) if cand.get("card") else None
                if not cand.get("http"):
                    _sleep()
            self.state.mark_seen(cand["url"])
            if detail and is_company:
                if not in_turkey(detail, cand.get("card", "")):
                    st["abroad"] += 1
                    continue
                detail["company_site"] = True
                if known_company and (not detail.get("company_from_ld") or detail.get("company") == "Unknown"):
                    detail["company"] = known_company
            if detail:
                st["card_only" if detail.get("card_only") else "jobs"] += 1
                detail.setdefault("url", cand["url"])
                if cand.get("card") and not detail.get("card_only"):
                    detail["card"] = cand["card"][:600]  # şehir filtresi kart konumunu da kullanır
                detail.update({"id": canonical_url(cand["url"]), "site": label,
                               "source_site": f"{folder.upper()} - {label.upper()}"})
                yield detail

    # ------------------------------------------------------------------
    def _launch(self, p):
        os.makedirs(BROWSER_PROFILE_DIR, exist_ok=True)
        args = ["--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
                "--disable-renderer-backgrounding", "--window-size=1366,900"]
        if BROWSER_WINDOW == "offscreen" and not HEADLESS:
            args.append("--window-position=-2400,-2400")
        kwargs = dict(headless=HEADLESS, no_viewport=True, args=args)
        try:
            return p.chromium.launch_persistent_context(BROWSER_PROFILE_DIR, channel=BROWSER_CHANNEL, **kwargs)
        except Exception as e:
            print(f"⚠️ Sistem Chrome'u açılamadı ({str(e).splitlines()[0][:80]}); yerleşik Chromium deneniyor.")
            return p.chromium.launch_persistent_context(BROWSER_PROFILE_DIR, **kwargs)

    # Chrome saatlerce açık kalınca bellek şişip GitHub makinesi düşüyordu (21.12.2026): her N linkte yeniden aç.
    RECYCLE_EVERY = int(os.getenv("BROWSER_RECYCLE_EVERY", "20"))

    def iter_jobs(self):
        n = len(self.plan)
        start = self.state.cursor % n if (self.use_cursor and n) else 0
        mode = "gerçek Chrome" + (" (headless)" if HEADLESS else "") + (" + patchright" if STEALTH else "")
        print(f"🌐 Tarama: {n} arama linki, Word sırasıyla"
              + (f", {start + 1}. linkten devam ({self.plan[start][0]})" if start else "") + f" | {mode}")
        with sync_playwright() as p:
            ctx = self._launch(p)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            current_folder = None
            try:
                for i in range(n):
                    idx = (start + i) % n
                    folder, url = self.plan[idx]
                    if not self._time_left():
                        if self.use_cursor:
                            self.state.cursor = idx
                        print(f"⏱️ Süre doldu; sonraki çalışma {idx + 1}. linkten ({folder}) devam edecek.")
                        return
                    if folder != current_folder:
                        current_folder = folder
                        print(f"\n📁 KLASÖR: [{folder.upper()}]")
                    yield from self._scrape_search_page(page, url, folder)
                    if self.RECYCLE_EVERY and (i + 1) % self.RECYCLE_EVERY == 0 and i + 1 < n:
                        try:
                            ctx.close()
                        except Exception:
                            pass
                        ctx = self._launch(p)
                        page = ctx.pages[0] if ctx.pages else ctx.new_page()
                if self.use_cursor:
                    self.state.cursor = 0  # tam tur bitti: yarın baştan (Turkish) başla
            finally:
                ctx.close()

    def print_health_report(self):
        print("\n📊 SİTE SAĞLIK RAPORU")
        print(f"   {'site':<20}{'sayfa':>6}{'kart':>6}{'yeni':>6}{'elendi':>7}{'yurtdışı':>9}{'detay':>7}"
              f"{'şehir':>6}{'kart-only':>10}{'engel':>6}{'hata':>5}")
        for label, s in sorted(self.stats.items()):
            flag = "  ❌ ilan linki yok" if s["cards"] == 0 else ""
            print(f"   {label[:19]:<20}{s['pages']:>6}{s['cards']:>6}{s['new']:>6}{s['prefiltered']:>7}"
                  f"{s['abroad']:>9}{s['jobs']:>7}{s['city']:>6}{s['card_only']:>10}{s['blocked']:>6}{s['errors']:>5}{flag}")
