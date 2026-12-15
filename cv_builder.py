"""İlana özel CV (PDF): cv-alperen-simsek.pdf ile AYNI düzen, yalnızca yazılar ilana göre değişir.

Kurallar:
  * İçerik yalnızca profile_data.py'deki CV verisinden gelir. Yeni araç, rakam, unvan ya da ifade EKLENMEZ;
    CV'deki hiçbir bilgi SİLİNMEZ (verify_cv bunu her üretimde kontrol eder).
  * CV her zaman İngilizce (Türkçe isteyen ilanlarda da). İlan cümleleri kopyalanmaz, pozisyon adı metne
    yazılmaz (yalnızca PDF meta verisinde): CV ilanın aynası değil, Alperen'in o ilana uyarlanmış CV'si gibi okunur.
  * Değişen şeyler: özet paragrafı (ilanın alanına en yakın gerçek deneyim öne çıkar, ilanın aradığı CV
    becerileri seçilir), her maddenin ilana en uygun varyantı (aynı bilgi, farklı vurgu), madde ve beceri sırası.
  * ATS: gerçek metin PDF, standart font (Arial / Liberation Sans), tek sütun, tek sayfa, tablo/görsel yok;
    eşleşen beceriler metinde (CV'deki adlarıyla); PDF meta verisi (başlık, konu, anahtar kelimeler) dolu.
  * Dosya adı sabit kalıp: cv-alperen-<N>-simsek.pdf (N her gönderimde bir artar, hafızada tutulur).
"""
from __future__ import annotations

import os

from config import PUBLIC_LOG
import re
import unicodedata
from datetime import date

import profile_data as P

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "cvs")
LINK_BLUE = (5, 99, 193)

FONT_CANDIDATES = [  # (regular, bold, italic, bold-italic) — Arial'e en yakın olanlar önce
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/ariali.ttf",
     "C:/Windows/Fonts/arialbi.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"),
]

STOPWORDS = set("""a an the and or of to in on for with by at as is are be will you your we our us this that from
have has it its their they them who what which into across about using use used work working job role team teams
can able must should would may also all any other more than such well per via within new strong good very
experience years year skills skill knowledge ability candidate position company please apply offer""".split())

# Özette kullanılabilecek beceriler: CV'de BİREBİR geçen adlar ve ilanda onları yakalayan desenler.
SUMMARY_SKILLS = [
    ("Python", r"\bpython\b"),
    ("SQL", r"\bsql\b"),
    ("Excel", r"\bexcel\b"),
    ("AI tools", r"\bai\b|\bllms?\b|chatgpt|\bgpt\b|prompt|generative|artificial intelligence|yapay zeka"),
    ("Power BI", r"power ?bi"),
    ("JavaScript", r"javascript|\bjs\b"),
    ("Root Cause Analysis", r"root[- ]cause|k[öo]k neden"),
]
DEFAULT_SUMMARY_SKILLS = ["Python", "SQL", "Excel", "AI tools"]

# Özetteki "... to <odak>" kısmı: hepsi CV maddelerinde geçen işlerden kurulu.
# Başlıkta alanı belirleyen kelimeler ("analyst" neredeyse her başlıkta var: data sayılmaz).
FOCUS_TITLE = {
    "compliance": r"complian|audit|risk|regulat|polic|control|kyc|aml|fraud|safety|governance|screening|uyum|denetim|"
                  r"mevzuat|i[çc] kontrol|masak|doland[ıi]r",
    "data": r"\bdata\b|\bbi\b|report|analytics|insight|dashboard|\bveri|rapor|analitik|i[şs] zekas",
    "automation": r"automat|python|developer|engineer|\bai\b|software|script|otomasyon|yaz[ıi]l[ıi]m|geli[şs]tirici",
    "operations": r"process|operation|quality|improv|procedure|service|customer|support|onboarding|s[üu]re[çc]|"
                  r"operasyon|kalite|iyile[şs]tir|planlama",
}

FOCUS = {
    "compliance": (r"complian|audit|risk|regulat|polic|control|kyc|aml|fraud|safety|governance|uyum|denetim|"
                   r"mevzuat|i[çc] kontrol|masak",
                   "risk management, quality assurance and resolving recurring audit errors"),
    "data": (r"\bdata\b|analy[st]|report|dashboard|insight|\bsql\b|power ?bi|\bbi\b|statistic|\bveri|rapor|analiz",
             "data analysis, Power BI dashboards and process improvement"),
    "automation": (r"automat|script|tool|python|workflow|developer|engineer|javascript|\bai\b|otomasyon|yaz[ıi]l[ıi]m",
                   "automation, data validation and process improvement"),
    "operations": (r"process|operation|quality|improv|efficien|procedure|service|customer|support|s[üu]re[çc]|"
                   r"operasyon|kalite|iyile[şs]tir|verimlilik",
                   "process improvement, quality assurance and risk management"),
}

# Özetteki "ne işte iyi" kısmı: CV'de BİREBİR geçen yöntemler; ilan hangilerini istiyorsa onlar öne çıkar.
METHODS = [
    ("risk management", r"\brisk"),
    ("quality assurance", r"quality assurance|\bqa\b|quality control|quality check|kalite (g[üu]vence|kontrol)"),
    ("Root Cause Analysis", r"root[- ]cause|5 whys|investigat|k[öo]k neden"),
    ("process improvement", r"process improvement|continuous improvement|improv\w+ (the )?process|optimi[sz]|"
                            r"s[üu]re[çc] (iyile[şs]tir|geli[şs]tir)|s[üu]rekli iyile[şs]tir"),
    ("data validation", r"data (validation|quality|accuracy|integrity)|validat|veri (do[gğ]rula|kalite)"),
    ("Power BI dashboards", r"dashboard|power ?bi|visuali[sz]|g[öo]sterge panel|g[öo]rselle[şs]tir"),
    ("automation", r"automat|otomasyon"),
    ("Agile/Kanban", r"\bagile\b|kanban|scrum|[çc]evik"),
]
METHOD_DEFAULTS = {
    "compliance": ["risk management", "quality assurance", "Root Cause Analysis"],
    "data": ["Power BI dashboards", "data validation", "process improvement"],
    "automation": ["automation", "data validation", "process improvement"],
    "operations": ["process improvement", "quality assurance", "risk management"],
}

# Maddelerde varyant seçerken ilanın alanına ait kelimeler biraz daha ağır basar (6 harflik kökler).
FOCUS_BOOST = {
    "compliance": "policy violat audit risk safety compli classi root",
    "data": "analyz analys python dashbo power report data",
    "automation": "automa tool browse develo javasc built",
    "operations": "produc improv quality error coordi team process",
}

# Özet cümleleri: her alan için birkaç açılış. Aynı ilan hep aynı metni alır, farklı ilanlar farklısını.
# Hepsi yalnızca CV'deki bilgileri kullanır; kalıp kelime (leverage, spearheaded...) yok.
LEADS = {
    "compliance": [
        "Analytical professional with 2 years of compliance experience at Amazon, analyzing 1,000+ cases monthly "
        "for EMEA/US risk teams and resolving recurring audit errors",
        "Compliance Associate with 2 years at Amazon, analyzing 1,000+ cases monthly for EMEA/US risk teams and "
        "tracing recurring audit errors to their root cause",
        "2 years of compliance experience at Amazon: safety policy reviews, 1,000+ cases monthly for EMEA/US risk "
        "teams and fixing recurring audit errors at the source",
    ],
    "data": [
        "Analytical professional with 2 years of experience at Amazon, analyzing 1,000+ cases monthly in Python and "
        "building Power BI dashboards for EMEA/US risk teams",
        "Analyst with 2 years at Amazon, working in Python on 1,000+ cases monthly and building Power BI dashboards "
        "for EMEA/US risk teams",
        "2 years at Amazon turning 1,000+ cases monthly into Python analysis and Power BI dashboards for EMEA/US "
        "risk teams",
    ],
    "automation": [
        "Analytical professional with 2 years of experience at Amazon, developing a browser-based automation tool "
        "that cut audit time from 5-10 minutes to 10-15 seconds per case",
        "Analyst who automates manual work; in 2 years at Amazon built a browser-based tool that cut audit time "
        "from 5-10 minutes to 10-15 seconds per case",
        "2 years at Amazon automating manual review work, including a browser-based tool that cut audit time from "
        "5-10 minutes to 10-15 seconds per case",
    ],
    "operations": [
        "Analytical professional with 2 years of experience at Amazon, leading internal project improvements "
        "across 4+ teams that helped to drop error rates by over 90%",
        "2 years at Amazon improving how work gets done, including an OCR translation project across 4+ teams "
        "that cut error rates by over 90%",
        "Process-minded analyst with 2 years at Amazon; led internal improvements across 4+ teams that dropped "
        "error rates by over 90%",
    ],
}
EDUCATION_LINES = [
    "Master's degree in Computer Science and Bachelor's degree in Mathematics.",
    "Holds a Master's in Computer Science (GPA 4.75/5.0) and a Bachelor's in Mathematics.",
    "Master's in Computer Science, Bachelor's in Mathematics.",
]
SKILL_LINES = [
    "Skilled in {skills} for {methods}.",
    "Works with {skills} every day; strongest in {methods}.",
    "Uses {skills} for {methods}.",
]
ENGLISH_LINES = [  # İngilizce isteyen ilanlarda özetin ilk cümlesi (ilk eleme genelde dil)
    "Fluent English (C1), native Turkish.",
    "Works in English at C1 level; native Turkish speaker.",
]


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def cv_filename(number: int) -> str:
    """cv-alperen-1-simsek.pdf, cv-alperen-2-simsek.pdf ..."""
    first, last = P.NAME.lower().split()[0], P.NAME.lower().split()[-1]
    return f"cv-{first}-{int(number)}-{last}.pdf"


def _clean_title(title: str) -> str:
    title = re.sub(r"\((?:[mkfwdx]\s*/\s*)+[mkfwdx]\)|\b[mkf]/[mkf](?:/[dx])?\b", "", title or "")
    title = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2B00-\u2BFF]", "", title)
    return re.sub(r"\s{2,}", " ", title).strip(" -|,")


def _clean_company(company: str) -> str:
    c = (company or "").strip()
    return "" if c.lower() in {"", "unknown", "see link", "see job link", "confidential"} else c


def _stems(text: str) -> list:
    return [w[:6] for w in re.findall(r"[a-z][a-z0-9+#/]{2,}", (text or "").replace("İ", "i").lower()) if w not in STOPWORDS]


def job_weights(job: dict) -> dict:
    """İlandaki kelime kökleri ve ağırlıkları: başlık 3 kat, açıklamada tekrar eden kelime biraz daha ağır."""
    weights: dict[str, float] = {}
    for s in _stems(job.get("description", "")[:6000]):
        weights[s] = min(weights.get(s, 0.7) + 0.3, 1.9)
    for s in _stems(job.get("title", "")):
        weights[s] = weights.get(s, 0) + 3.0
    return weights


def _lead_score(text: str, weights: dict, n_words: int = 9) -> float:
    """Cümlenin ilk kelimeleri ilanla ne kadar örtüşüyor? (ATS ve okuyan kişi ilk kelimelere bakar)"""
    lead = _stems(" ".join(text.split()[:n_words]))
    return sum(weights.get(s, 0) for s in set(lead))


def _full_score(text: str, weights: dict) -> float:
    stems = set(_stems(text))
    return sum(weights.get(s, 0) for s in stems) / (len(stems) ** 0.5 or 1)


def _pick_variant(variants: list, weights: dict) -> str:
    """Bilgisi aynı varyantlardan, ilanın kelimeleriyle başlayanı seç; eşitlikte orijinal kalır."""
    best, best_score = variants[0], _lead_score(variants[0], weights) + 0.01
    for v in variants[1:]:
        s = _lead_score(v, weights)
        if s > best_score:
            best, best_score = v, s
    return best


def _order_by_relevance(items: list, weights: dict, key=lambda x: x) -> list:
    """Kararlı sıralama: yalnızca belirgin farkta yer değişir (küçük farklarda CV'nin orijinal sırası)."""
    scored = [(-(round(_full_score(key(it), weights) / 1.5)), i, it) for i, it in enumerate(items)]
    return [it for _, _, it in sorted(scored)]


def _order_skills(items: list, job_text: str) -> list:
    """Beceri öğelerini ilanda geçenler öne gelecek şekilde sırala; hiçbirini silme."""
    def hit(item: str) -> bool:
        parts = re.split(r"[/()]| \(", item.lower())
        return any(p.strip() and re.search(rf"(?<![\w]){re.escape(p.strip())}(?![\w])", job_text) for p in parts)
    return [i for i in items if hit(i)] + [i for i in items if not hit(i)]


def _join(items: list) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ---------------------------------------------------------------------------
# İçerik
# ---------------------------------------------------------------------------
def base_cv() -> dict:
    """Orijinal CV (cv-alperen-simsek.pdf) — karşılaştırma için referans."""
    return {
        "summary": P.CV_SUMMARY,
        "experience": [{**e, "bullets": [b[0] for b in e["bullets"]]} for e in P.CV_EXPERIENCE],
        "education": list(P.CV_EDUCATION),
        "volunteering": [{**e, "bullets": [b[0] for b in e["bullets"]]} for e in P.CV_VOLUNTEERING],
        "project": P.CV_PROJECT[0], "awards": list(P.CV_AWARDS),
        "skills": [(label, list(items)) for label, items in P.CV_SKILL_LINES],
        "languages": list(P.CV_LANGUAGES), "role": "", "company": "", "keywords": [],
    }


def _seed(job: dict) -> int:
    """Aynı ilan hep aynı CV'yi alır; farklı ilanlar farklı cümle kombinasyonlarını."""
    import hashlib
    return int(hashlib.sha1(f"{job.get('url')}|{job.get('title')}|{job.get('company')}".encode()).hexdigest(), 16)


def _pick(options: list, seed: int, slot: int):
    return options[(seed >> (slot * 4)) % len(options)]


def job_focus(job: dict) -> str:
    """İlanın ana alanı: compliance / data / automation / operations (başlık açıklamadan ağır basar)."""
    text = f"{job.get('title', '')}\n{job.get('description', '')}".replace("İ", "i").lower()
    scores = {k: len(re.findall(pat, text)) for k, (pat, _) in FOCUS.items()}
    title = (job.get("title") or "").replace("İ", "i").lower()
    for k, pat in FOCUS_TITLE.items():
        if re.search(pat, title):
            scores[k] += 8
    if not any(scores.values()):
        return "operations"  # orijinal CV cümlesine en yakın
    return max(scores, key=lambda k: (scores[k], k == "operations"))


def tailored_summary(job: dict) -> str:
    """İngilizce, ilanın alanına göre uyarlanmış özet. Yalnızca CV'deki bilgiler; ilan cümleleri alıntılanmaz.

    Beceriler ilanın sırasıyla değil CV'deki sabit sırayla yazılır: özet ilanın aynası gibi görünmesin.
    """
    text = f"{job.get('title', '')}\n{job.get('description', '')}".replace("İ", "i").lower()
    order = [name for name, _ in SUMMARY_SKILLS]
    wanted = [name for name, pat in SUMMARY_SKILLS if re.search(pat, text)][:4]
    for name in DEFAULT_SUMMARY_SKILLS:
        if len(wanted) >= 4:
            break
        if name not in wanted:
            wanted.append(name)
    skills = sorted(wanted, key=order.index)
    focus = job_focus(job)
    seed = _seed(job)
    # İlanın istediği (ve CV'de gerçekten olan) yöntemler önce; yetmezse alanın varsayılanları.
    methods = [name for name, pat in METHODS if re.search(pat, text)]
    methods = methods + [m for m in METHOD_DEFAULTS[focus] if m not in methods]
    # Beceri listesinde zaten geçen şey ("Power BI" / "Power BI dashboards") iki kez yazılmasın.
    methods = [m for m in methods if not any(m.lower().startswith(s.lower()) for s in skills)][:3]
    lead = _pick(LEADS[focus], seed, 0) + "."
    edu = _pick(EDUCATION_LINES, seed, 1)
    skill_line = _pick(SKILL_LINES, seed, 2).format(skills=_join(skills), methods=_join(methods))
    parts = [lead, edu, skill_line, P.CV_WORK_PERMIT]
    if re.search(r"\benglish\b|ingilizce", text):  # dil şartı ilk elemede bakılan şey: en başa
        parts.insert(0, _pick(ENGLISH_LINES, seed, 3))
    return " ".join(p for p in parts if p)


def build_cv(job: dict, matched_skills: list | None = None) -> dict:
    focus = job_focus(job) if (job.get("title") or job.get("description")) else "operations"
    weights = job_weights(job)
    for stem in FOCUS_BOOST[focus].split():  # alanın kelimeleriyle başlayan varyant öne geçsin
        weights[stem] = weights.get(stem, 0) + 2.0
    job_text = f"{job.get('title', '')}\n{job.get('description', '')}".replace("İ", "i").lower()
    role = _clean_title(job.get("title") or "")
    company = _clean_company(job.get("company"))

    experience = []
    for e in P.CV_EXPERIENCE:
        bullets = [_pick_variant(b, weights) for b in e["bullets"]]
        experience.append({**e, "bullets": _order_by_relevance(bullets, weights)})
    volunteering = [{**e, "bullets": [_pick_variant(b, weights) for b in e["bullets"]]} for e in P.CV_VOLUNTEERING]

    # Pozisyon/şirket adı CV metnine yazılmaz (ilana fazla benzemesin); yalnızca PDF meta verisinde durur.
    keywords = [role, company] + list(matched_skills or []) + [P.NAME, "CV", "Resume"]
    return {
        "summary": tailored_summary(job),
        "experience": experience, "education": list(P.CV_EDUCATION), "volunteering": volunteering,
        "project": _pick_variant(P.CV_PROJECT, weights), "awards": list(P.CV_AWARDS),
        "skills": [(label, _order_skills(items, job_text)) for label, items in P.CV_SKILL_LINES],
        "languages": list(P.CV_LANGUAGES), "role": role, "company": company,
        "keywords": [k for k in keywords if k],
    }


def _plain(t: str) -> str:
    """Biçim işaretlerini (__italik__) at."""
    return t.replace("__", "")


def cv_text(cv: dict) -> str:
    """CV'nin düz metni (kontroller ve testler için)."""
    parts = [P.NAME, cv["summary"]]
    for e in cv["experience"] + cv["education"] + cv["volunteering"]:
        parts += [e["org"], e["place"], _plain(e["role"]), e["dates"]] + e.get("bullets", [])
    parts.append(P.CV_PROJECT_NAME + " " + cv["project"])
    parts += [f"{t} – {o} {d}" for t, o, d in cv["awards"]]
    parts += [f"{label}: " + ", ".join(items) for label, items in cv["skills"]]
    parts += [f"{l} {lvl}" for l, lvl in cv["languages"]]
    return "\n".join(parts)


def cv_prose(cv: dict) -> str:
    """Yalnızca yazı içeriği (özet, maddeler, proje): üslup kontrolü için; tarih/başlık satırları hariç."""
    bullets = [b for e in cv["experience"] + cv["volunteering"] for b in e.get("bullets", [])]
    return "\n".join([cv["summary"], *bullets, cv["project"]])


def _fold(t: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", t)).lower()


def verify_cv(cv: dict) -> list:
    """Uydurma ya da eksik var mı? Orijinal CV ile karşılaştırır (boş liste = sorun yok)."""
    from matcher import _skill_pattern

    original = _fold(cv_text(base_cv()))
    out = _fold(cv_text(cv))
    problems = []
    # 1) Hiçbir bilgi silinmemeli: bütün rakamlar, kurumlar, unvanlar, tarihler, beceriler ve ödüller yerinde.
    for tok in sorted(set(re.findall(r"\d+(?:\.\d+)?[%+]?", original))):
        if tok not in out:
            problems.append(f"rakam kayboldu: {tok}")
    must = [P.CV_PROJECT_NAME] + [x for e in P.CV_EXPERIENCE + P.CV_EDUCATION + P.CV_VOLUNTEERING
                                  for x in (e["org"], e["place"], e["role"], e["dates"])]
    must += [i for _, items in P.CV_SKILL_LINES for i in items] + [t for t, _, _ in P.CV_AWARDS]
    must += [f"{l} {lvl}" for l, lvl in P.CV_LANGUAGES]
    for m in must:
        if _fold(_plain(m)) not in out:
            problems.append(f"eksik: {m}")
    for e_orig, e_new in zip(P.CV_EXPERIENCE + P.CV_VOLUNTEERING, cv["experience"] + cv["volunteering"]):
        if len(e_new["bullets"]) != len(e_orig["bullets"]):
            problems.append(f"madde sayısı değişti: {e_orig['org']}")
    # 2) Yeni araç/beceri eklenmemeli: CV'de geçmeyen bir sözlük terimi çıktıda geçiyorsa uydurmadır.
    for term in P.SKILL_VOCAB:
        pat = re.compile(_skill_pattern(term), re.I)
        if pat.search(out) and not pat.search(original):
            problems.append(f"CV'de olmayan terim eklendi: {term}")
    return problems


# ---------------------------------------------------------------------------
# PDF (orijinal düzen: US Letter, ortalanmış başlıklar, sağa yaslı yer/tarih)
# ---------------------------------------------------------------------------
def _ascii(text: str) -> str:
    text = (text.replace("ł", "l").replace("Ł", "L").replace("—", "-").replace("–", "-").replace("’", "'")
            .replace("“", '"').replace("”", '"').replace("•", "-"))
    return unicodedata.normalize("NFKD", text).encode("latin-1", "ignore").decode("latin-1")


def _render(cv: dict, scale: float):
    from fpdf import FPDF

    pdf = FPDF(format="Letter", unit="mm")
    side = 11.5
    pdf.set_margins(side, 7 * scale + 2, side)
    pdf.set_auto_page_break(True, margin=4)
    title = f"{P.NAME} - CV" + (f" - {cv['role']}" if cv["role"] else "")
    pdf.set_title(title)
    pdf.set_author(P.NAME)
    pdf.set_subject(f"CV for {cv['role']}" + (f" at {cv['company']}" if cv["company"] else "") if cv["role"] else "CV")
    pdf.set_keywords(", ".join(cv["keywords"]))
    pdf.set_creator(P.NAME)
    pdf.add_page()

    font, conv = "helvetica", _ascii
    for reg, bold, ital, boldital in FONT_CANDIDATES:
        if os.path.exists(reg) and os.path.exists(bold):
            pdf.add_font("cv", "", reg)
            pdf.add_font("cv", "B", bold)
            pdf.add_font("cv", "I", ital if os.path.exists(ital) else reg)
            pdf.add_font("cv", "BI", boldital if os.path.exists(boldital) else bold)
            font, conv = "cv", (lambda t: t)
            break
    s = scale
    w = pdf.epw
    body = 10.6 * s
    lh = 4.45 * s

    def esc(t: str) -> str:  # fpdf2 markdown işaretlerinin metinde yanlışlıkla tetiklenmesin
        return conv(t).replace("**", "* *").replace("__", "_ _").replace("--", "- -")

    def gdpr():
        pdf.set_font(font, "B", 4.6 * s)
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(w, 1.9 * s, conv(P.GDPR_CLAUSE), align="C", new_x="LMARGIN", new_y="NEXT")

    def heading(text: str):
        pdf.ln(0.9 * s)
        pdf.set_font(font, "BU", 13 * s)
        pdf.cell(w, 5.6 * s, conv(text), align="C", new_x="LMARGIN", new_y="NEXT")

    def two_sides(left: str, right: str, lstyle: str, rstyle: str, size: float, indent: float = 0,
                  md: bool = False):
        y = pdf.get_y()
        pdf.set_font(font, rstyle, size)
        rw = pdf.get_string_width(conv(right)) + 1
        pdf.set_xy(pdf.l_margin + w - rw, y)
        pdf.cell(rw, lh, conv(right), align="R")
        pdf.set_font(font, lstyle, size)
        pdf.set_xy(pdf.l_margin + indent, y)
        if md:  # "__Computer Science__" gibi italik parçalar
            parts = conv(left).split("__")
            left = "".join(f"__{p}__" if i % 2 else p.replace("--", "- -") for i, p in enumerate(parts))
            pdf.cell(w - rw - indent - 1, lh, left, align="L", markdown=True)
        else:
            pdf.cell(w - rw - indent - 1, lh, conv(left), align="L")
        pdf.set_xy(pdf.l_margin, y + lh)

    def bullet(text: str, indent: float = 3.5):
        pdf.set_font(font, "", body)
        pdf.set_x(pdf.l_margin + indent)
        bw = pdf.get_string_width(conv("• ")) + 0.6
        pdf.cell(bw, lh, conv("•"))
        pdf.multi_cell(w - indent - bw, lh, conv(text), align="L", new_x="LMARGIN", new_y="NEXT")

    def entry(e: dict):
        two_sides(e["org"], e["place"], "B", "B", 11.4 * s)
        two_sides(e["role"], e["dates"], "", "I", 10.9 * s, md="__" in e["role"])
        for b in e.get("bullets", []):
            bullet(b)
        pdf.ln(1.2 * s)

    # Başlık (yeni CV'de GDPR metni yalnızca en altta)
    pdf.set_font(font, "B", 22 * s)
    pdf.cell(w, 8.6 * s, conv(P.NAME), align="C", new_x="LMARGIN", new_y="NEXT")
    contact = [f"**{esc(P.LOCATION)}**"] + ([f"**Mobile:** {esc(P.PHONE)}"] if P.PHONE else [])
    pdf.set_font(font, "", 11.4 * s)
    pdf.multi_cell(w, 5 * s, "   **|** ".join(contact), align="C", markdown=True, new_x="LMARGIN", new_y="NEXT")
    links = [(x, ("mailto:" + x) if "@" in x else ("https://" + x.removeprefix("https://"))) for x in
             (P.EMAIL, P.LINKEDIN, P.GITHUB) if x]
    if links:
        pdf.set_font(font, "U", 11.4 * s)
        sep = " - "
        total = sum(pdf.get_string_width(conv(t)) for t, _ in links) + pdf.get_string_width(sep) * (len(links) - 1)
        pdf.set_x(pdf.l_margin + (w - total) / 2)
        for i, (t, url) in enumerate(links):
            if i:
                pdf.set_font(font, "", 11.4 * s)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(pdf.get_string_width(sep), 5 * s, sep)
                pdf.set_font(font, "U", 11.4 * s)
            pdf.set_text_color(*LINK_BLUE)
            pdf.cell(pdf.get_string_width(conv(t)), 5 * s, conv(t), link=url)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(5 * s)
    # Özet
    pdf.set_font(font, "", body)
    summary = esc(cv["summary"])
    if P.CV_WORK_PERMIT:  # CV'deki gibi kalın (Türkiye CV'sinde bu satır yok)
        summary = summary.replace(esc(P.CV_WORK_PERMIT), f"**{esc(P.CV_WORK_PERMIT)}**")
    pdf.set_x(pdf.l_margin + 4)
    pdf.multi_cell(w - 8, lh, summary, align="C", markdown=True, new_x="LMARGIN", new_y="NEXT")

    heading("PROFESSIONAL EXPERIENCE")
    for e in cv["experience"]:
        entry(e)
    heading("EDUCATION")
    for e in cv["education"]:
        entry(e)
    heading("VOLUNTEERING")
    for e in cv["volunteering"]:
        entry(e)
    heading("PROJECTS")
    pdf.set_font(font, "", body)
    pdf.multi_cell(w, lh, f"**__{esc(P.CV_PROJECT_NAME)}__** {esc(cv['project'])}", markdown=True, align="L",
                   new_x="LMARGIN", new_y="NEXT")
    heading("AWARDS & CERTIFICATES")
    for t, org, d in cv["awards"]:
        y = pdf.get_y()
        pdf.set_font(font, "I", 10.9 * s)
        dw = pdf.get_string_width(conv(d)) + 1
        pdf.set_xy(pdf.l_margin + w - dw - 8, y)
        pdf.cell(dw, lh, conv(d), align="R")
        pdf.set_xy(pdf.l_margin, y)
        pdf.set_font(font, "", 10.9 * s)
        pdf.cell(w - dw - 10, lh, f"**{esc(t)}** – {esc(org)}" if conv is not _ascii else f"**{esc(t)}** - {esc(org)}",
                 markdown=True)
        pdf.set_xy(pdf.l_margin, y + lh)
    heading("SKILLS")
    for label, items in cv["skills"]:
        size = body  # CV'deki gibi: uzun satır tek satıra sığana kadar punto küçülür (en fazla %18)
        while size > body * 0.82:
            pdf.set_font(font, "B", size)
            need = pdf.get_string_width(conv(f"• {label}: "))
            pdf.set_font(font, "", size)
            if need + pdf.get_string_width(conv(", ".join(items))) < w - 4:
                break
            size -= 0.2
        pdf.set_font(font, "", size)
        pdf.set_x(pdf.l_margin + 2)
        dot = "•" if conv is not _ascii else "-"
        pdf.multi_cell(w - 2, lh, f"{dot} **{esc(label)}:** " + esc(", ".join(items)), markdown=True, align="L",
                       new_x="LMARGIN", new_y="NEXT")
    heading("LANGUAGES")
    y = pdf.get_y()
    pdf.set_font(font, "", 10.9 * s)
    langs = [f"**{esc(lang)}** {esc(level)}" for lang, level in cv["languages"]]
    widths = [pdf.get_string_width(conv(f"{lang} {level}")) * 1.08 + 1 for lang, level in cv["languages"]]
    # orijinaldeki gibi: ilki solda, sonuncusu sağda, ortadaki aradaki boşluğun ortasında
    xs = [pdf.l_margin, None, pdf.l_margin + w - widths[-1]]
    gap_left, gap_right = pdf.l_margin + widths[0], xs[2]
    xs[1] = gap_left + (gap_right - gap_left - widths[1]) / 2
    for x, wd, txt in zip(xs, widths, langs):
        pdf.set_xy(x, y)
        pdf.cell(wd, lh + 0.6, txt, markdown=True)
    pdf.set_xy(pdf.l_margin, y + lh + 2.2 * s)
    gdpr()
    return pdf


def verify_cv_pdf(path: str, cv: dict) -> list:
    """PDF'i bir ATS gibi oku: tek sayfa mı, metin çıkarılabiliyor mu, pozisyon ve beceriler okunuyor mu?"""
    try:
        from pypdf import PdfReader
    except ImportError:
        return []
    try:
        reader = PdfReader(path)
        text = _fold(" ".join((p.extract_text() or "") for p in reader.pages))
    except Exception as e:
        return [f"PDF okunamadı: {e}"]
    problems = []
    if len(reader.pages) != 1:
        problems.append(f"{len(reader.pages)} sayfa (1 olmalı)")
    for needle in [P.NAME, "Compliance Associate", "Python", "Power BI"]:
        if needle and _fold(needle) not in text:
            problems.append(f"metinde okunamıyor: {needle!r}")
    return problems


def write_cv_pdf(job: dict, number: int, matched_skills: list | None = None, out_dir: str | None = None) -> str:
    cv = build_cv(job, matched_skills)
    problems = verify_cv(cv)
    if problems:  # uydurma/eksik varsa ilana özel sürüm yerine orijinal CV gönderilir
        print(f"   ⚠️ CV kontrolü başarısız, orijinal metin kullanılıyor: {'; '.join(problems[:4])}")
        cv = {**base_cv(), "role": cv["role"], "company": cv["company"], "keywords": cv["keywords"]}
    base = out_dir or os.path.join(OUTPUT_DIR, date.today().isoformat())
    os.makedirs(base, exist_ok=True)
    path = os.path.join(base, cv_filename(number))
    for scale in [round(1.10 - 0.02 * i, 2) for i in range(15)]:  # tek sayfaya sığan en büyük ölçek
        pdf = _render(cv, scale)
        if pdf.page_no() == 1:
            break
    pdf.output(path)
    from style_check import ai_style_issues
    pdf_problems = verify_cv_pdf(path, cv) + [f"yapay zekâ izi: {i}" for i in
                                             ai_style_issues(cv_prose(cv), check_rhythm=False)]
    if pdf_problems:
        print(f"   ⚠️ CV PDF kontrolü ({'PDF' if PUBLIC_LOG else os.path.basename(path)}): " + "; ".join(pdf_problems))
    return path
