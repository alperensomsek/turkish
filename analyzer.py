"""İlan eleme ve puanlama.

Akış:
  1. title_prefilter()  -> sadece başlığa bakar; detay sayfası açılmadan önce
                           kesin uymayanları atar (zaman/kota tasarrufu).
  2. hard_reject()      -> tam metin kuralları: şehir (İstanbul/Kocaeli/Bursa/Ankara/Balıkesir/Eskişehir/Kütahya
                           ya da remote), ilan dili (yalnızca İngilizce/Türkçe), yabancı dil şartı, tecrübe yılı,
                           istenmeyen teknoloji, staj, anti-bot sayfası.
  3. matcher.score()    -> çevrimdışı AI modeli + beceri karşılama oranı (matcher.py).
"""
from __future__ import annotations

import re

from big_companies import small_company_reason
from config import BIG_COMPANIES_ONLY, BLACK_LIST_COMPANIES, MAX_YEARS_EXPERIENCE
from location_filter import location_reject
from matcher import JobMatcher

# ---------------------------------------------------------------------------
# Kural tabloları
# ---------------------------------------------------------------------------
# Başlıkta geçerse kesin ret (üst düzey kıdem).
SENIOR_TITLE_RE = re.compile(
    r"\b(senior|sr\.?|lead|leader|head|director|principal|manager|managing|vp|vice president|chief|"
    r"c[eft]o|architect|staff engineer|expert|partner|supervisor|team ?leader|"
    # Türkçe: kıdemli, müdür(ü), yönetici(si), direktör(ü), şef(i), lider(i), başkan(ı)
    r"k[ıi]demli|m[üu]d[üu]r\w*|y[öo]netici(?!\s+(aday|yard[ıi]mc))\w*|direkt[öo]r\w*|[şs]efi?|lider\w*|ba[şs]kan\w*|"
    r"genel koordinat[öo]r\w*|b[öo]l[üu]m sorumlusu)\b",
    re.I,
)
INTERN_TITLE_RE = re.compile(r"\b(intern|internship|trainee|student\w*|apprentice|stajyer\w*|staj\w*|"
                             r"[öo][gğ]renci\w*|part[- ]time|yar[ıi] zamanl[ıi])\b", re.I)

# İstenmeyen teknolojiler. (Önceki sürümdeki r'\bc\+\+\b' ve r'\b\.net\b' asla eşleşmiyordu.)
EXCLUDED_TECH = {
    "Java": r"\bjava\b(?!\s*script)",
    "C++": r"(?<![\w])c\+\+",
    "C#": r"(?<![\w])c#(?![\w])",
    ".NET": r"(?<![\w])\.net\b|\basp\.net\b|\bdotnet\b",
    "Spring": r"\bspring\s*(boot|framework|mvc)\b",
    "Go": r"\bgolang\b",
    "Rust": r"\brust\b",
    "PHP": r"\bphp\b",
    "Ruby": r"\bruby\b",
    "Flutter": r"\bflutter\b",
    "Angular": r"\bangular(js)?\b",
    "React": r"\breact(\.?js)?\b(?!\s+(to|quickly|fast|promptly|appropriately))",
    "Salesforce": r"\bsalesforce\b",
    "SAP": r"\bsap\b",
}

# Ret sebebi olan yabancı diller (İngilizce ve Türkçe hariç her şey).
BANNED_LANGUAGES = [
    # Türkçe adları ("iyi derecede Almanca bilen")
    "almanca", "frans[ıi]zca", "ispanyolca", "italyanca", "rus[çc]a", "arap[çc]a", "[çc]ince", "japonca", "korece",
    "felemenk[çc]e", "hollandaca", "portekizce", "leh[çc]e", "yunanca", "bulgarca", "romence", "ukraynaca",
    "fars[çc]a", "macarca", "[çc]ek[çc]e", "isve[çc][çc]e", "polish", "polski",
    "german", "deutsch", "french", "italian", "spanish", "dutch", "portuguese", "czech",
    "slovak", "hungarian", "romanian", "swedish", "norwegian", "danish", "finnish",
    "greek", "hebrew", "arabic", "russian", "ukrainian", "japanese", "chinese",
    "mandarin", "korean", "bulgarian", "croatian", "serbian", "lithuanian", "latvian", "estonian",
]
# Dil adının yakınında bunlardan biri varsa "şart" sayılır...
LANG_REQUIREMENT_RE = re.compile(
    r"\b(b2|c1|c2|fluent|fluency|native|proficien\w*|advanced|very good|excellent|"
    r"business[- ]level|communicative|spoken|written|speaking|speaker|language skills?|"
    r"required|must|mandatory|essential|"
    r"iyi (derecede|seviyede|d[üu]zeyde)|ileri (derecede|seviyede|d[üu]zeyde)|ak[ıi]c[ıi]|bilen|bilgisine sahip|"
    r"konu[şs]abilen|hakim|h[âa]kim|[şs]art\w*|zorunlu|anadil\w*|yetkin)\b",
    re.I,
)
# ...ama bunlardan biri varsa "artı" sayılır ve ret sebebi değildir.
SOFT_CONTEXT_RE = re.compile(
    r"(nice to have|is a plus|would be a plus|an? (advantage|asset|plus)|advantageous|"
    r"beneficial|preferred|desirable|optional|bonus|tercih (sebebi|nedeni)\w*|tercihen|tercih edil\w*|"
    r"art[ıi] (olarak )?de[gğ]erlendir\w*|avantaj\w*)",
    re.I,
)

ELIGIBILITY_PATTERN = (
    r"\b(eu|e\.u\.|european union|eea|polish|uk|us|u\.s\.) (citizenship|citizens?|nationals?|passport)\b"
    r"|\bsecurity clearance\b|\bnato (secret|clearance)\b|\bpoświadczeni\w* bezpieczeństwa\b"
    r"|\bobywatelstw\w* polskie\w*\b|\bcitizenship (is )?(required|mandatory)\b"
)
ENGLISH_STOPWORDS = set("the and to of a in for with you we our will is are on as be your this that or an at by from have".split())
# "de/da/en" bilerek yok: İspanyolca/Fransızcada da çok sık geçiyorlar.
TURKISH_STOPWORDS = set("""ve bir için ile bu olarak çok veya olan iş deneyim aranan ilgili sahip tercihen
olmak konusunda bilgi bilgisi iyi düzeyde yıl yıllık tecrübe tecrübeli alanında görev görevler sorumluluklar
nitelikler genel tanımı biz bizim ekibimize ilan pozisyon şirketimiz""".split())
LETTERS_RE = re.compile(r"[a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ]")
YEARS_RE = re.compile(
    r"(?:at least|min(?:imum|\.)?|over|more than|en az|asgari)?\s*(\d{1,2})\s*(?:\+|-|–|to|ila)?\s*(\d{1,2})?\s*"
    r"\+?\s*(?:years?|yrs?|y[ıi]l(?:l[ıi]k)?|sene(?:lik)?)",
    re.I,
)


def _windows(text: str, pattern: str, before: int = 70, after: int = 70):
    for m in re.finditer(pattern, text, re.I):
        yield text[max(0, m.start() - before): m.end() + after], m


def _is_required(window: str) -> bool:
    return bool(LANG_REQUIREMENT_RE.search(window)) and not SOFT_CONTEXT_RE.search(window)


class JobAnalyzer:
    def __init__(self, matcher: JobMatcher | None = None):
        self.matcher = matcher or JobMatcher()

    # ------------------------------------------------------------------
    # 1) Başlık ön filtresi (detay sayfası açılmadan önce)
    # ------------------------------------------------------------------
    def title_prefilter(self, title: str) -> str:
        """Ret sebebi döner; uygunsa boş string."""
        t = title or ""
        m = SENIOR_TITLE_RE.search(t)
        if m:
            return f"Seniority in title ({m.group(0)})"
        m = INTERN_TITLE_RE.search(t)
        if m:
            return f"Intern/student role ({m.group(0)})"
        for name, pat in EXCLUDED_TECH.items():
            if re.search(pat, t, re.I):
                return f"Excluded tech in title ({name})"
        for lang in BANNED_LANGUAGES:
            if re.search(rf"\b{lang}\b", t, re.I):
                return f"Foreign language in title ({lang})"
        return ""

    # ------------------------------------------------------------------
    # 2) Tam metin kesin ret kuralları
    # ------------------------------------------------------------------
    def hard_reject(self, job: dict) -> str:
        title = job.get("title", "")
        desc = job.get("description", "")
        company = (job.get("company") or "").lower()
        text = f"{title}\n{desc}"

        if company and any(b.lower() in company for b in BLACK_LIST_COMPANIES):
            return f"Blacklisted company ({job.get('company')})"
        # İş sitelerindeki küçük/bilinmeyen firmalar ve "gizli firma" ilanları (şirket kariyer sayfaları hariç).
        if BIG_COMPANIES_ONLY and not job.get("company_site"):
            small = small_company_reason(job.get("company") or "")
            if small:
                return f"Not a large company: {small}"

        reason = self.title_prefilter(title)
        if reason:
            return reason

        # Şehir: yalnızca İstanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir, Kütahya ya da uzaktan.
        reason = location_reject(job)
        if reason:
            return reason

        if len(desc) < 1500 and re.search(r"captcha|security (check|verification)|verify(ing)? you are (a )?human|access denied|cloudflare|additional verification required|just a moment", desc, re.I):
            return "Anti-bot / blocked page"

        # İlan dili: yalnızca İngilizce ya da Türkçe (bağlaç oranları; site menüleri bağlaç içermez).
        words = re.findall(r"[a-zçğıöşüâîû]+", desc.replace("İ", "i").lower())
        n = len(words) or 1
        en = sum(w in ENGLISH_STOPWORDS for w in words) / n
        tr = sum(w in TURKISH_STOPWORDS for w in words) / n

        # Uygunluk kapısı: başka ülke vatandaşlığı / yurt dışı güvenlik izni şartı = ret (Alperen T.C. vatandaşı).
        for window, m in _windows(text, ELIGIBILITY_PATTERN, before=40, after=40):
            if not SOFT_CONTEXT_RE.search(window) and not re.search(r"\bnot (required|necessary)\b|\bno need\b", window, re.I):
                return f"Eligibility: requires {m.group(0).strip()}"

        # İlan İngilizce veya Türkçe değilse (İspanyolca, Almanca... ilanlar) ret.
        if len(words) >= 80:
            if en < 0.06 and tr < 0.04:
                return f"Posting not in English/Turkish (EN stopwords {en:.0%})"

        for lang in BANNED_LANGUAGES:
            for window, _ in _windows(text, rf"\b{lang}\b", before=45, after=35):
                if _is_required(window) or re.search(rf"\b(with|speaking|-speaking)\s+{lang}\b|\b{lang}[- ]speak", window, re.I):
                    return f"Requires foreign language ({lang})"

        # İstenmeyen teknoloji: "nice to have" bağlamında değilse ret.
        for name, pat in EXCLUDED_TECH.items():
            for window, _ in _windows(desc, pat, before=60, after=40):
                if not SOFT_CONTEXT_RE.search(window):
                    return f"Excluded tech stack ({name})"

        years = self.required_years(text)
        if years is not None and years > MAX_YEARS_EXPERIENCE:
            return f"Requires {years}+ years of experience"

        return ""

    @staticmethod
    def required_years(text: str):
        """'3-5 years of experience' -> 3, 'at least 5 years' -> 5. Bulamazsa None."""
        found = []
        for m in YEARS_RE.finditer(text):
            ctx = text[m.start(): m.end() + 60].replace("İ", "i").lower()
            if not re.search(r"experience|exp\.|background|deneyim|tecr[üu]be|i[şs] hayat", ctx):
                continue
            if SOFT_CONTEXT_RE.search(text[max(0, m.start() - 40): m.end() + 60]):
                continue
            lo = int(m.group(1))
            if 0 < lo <= 15:  # "20 years of experience in the market" = şirket tanıtımı
                found.append(lo)
        return max(found) if found else None

    # ------------------------------------------------------------------
    def evaluate_job(self, job: dict) -> dict:
        reason = self.hard_reject(job)
        if reason:
            return {"match_score": 0, "reason": f"HARD REJECT: {reason}", "matched_skills": [],
                    "missing_skills": [], "skill_total": 0, "job_vec": None, "engine": "rules"}
        years = self.required_years(job.get("title", "") + "\n" + job.get("description", ""))
        return self.matcher.score(job, required_years=years)
