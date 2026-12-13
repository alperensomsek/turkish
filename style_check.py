"""Metin "yapay zekâ yazmış gibi" görünüyor mu? Çevrimdışı, kural tabanlı kontrol (CV ve cover letter için).

AI dedektörleri (GPTZero, ZeroGPT...) temelde şunlara bakar ve biz de aynılarına bakıyoruz:
  * Kalıp kelimeler: delve, leverage, spearheaded, seamless, robust, "I am confident"... (insan yazısında nadir)
  * Tekdüzelik: bütün cümleler aynı uzunlukta (insan yazısında kısa ve uzun cümleler karışık olur, "burstiness")
  * Aynı kelimeyle başlayan art arda cümleler, uzun tire (—) kullanımı
Sonuç bir uyarı listesidir (boş = temiz). Üretim durmaz; konsola yazılır ve testler varyantları bununla denetler.
"""
from __future__ import annotations

import re
import statistics

# Yapay zekâ metinlerinde sık, insan yazısında nadir kalıplar (mektup + CV).
AI_TELLS = re.compile(
    r"\bdelv\w*|\bthrilled\b|\bexcited to\b|\beager to\b|\bdynamic\b|fast-paced|\bfurthermore\b|\bmoreover\b|"
    r"\badditionally\b|i am confident|\bseamless\w*|\brobust\b|\btestament\b|\bspearhead\w*|\bhoned\b|\brealm\b|"
    r"\btapestry\b|cutting-edge|\bunwavering\b|in today's|\bjourney\b|\binvaluable\b|\bmeticulous\w*|"
    r"\bnavigat\w* the\b|\bfoster\w*\b|\bempower\w*\b|\bholistic\b|\bplethora\b|\bkeen interest\b|"
    r"\bperfect fit\b|\bideal candidate\b|\buniquely\b|\bsynerg\w*|\bstrive\b|\bwell-versed\b|"
    # CV'lerde dedektörlerin ve İK'nın "AI yazmış" dediği fiil/sıfatlar
    r"\bleverag\w*|\butiliz\w*|\bstreamlin\w*|\borchestrat\w*|\bresults-driven\b|proven track record|"
    r"\bdetail-oriented\b|\bpassionate\b|\bself-starter\b|\bgo-getter\b|\bpivotal\b|\bparamount\b|"
    r"\bcomprehensive\b|\bmultifaceted\b|\bendeavou?r\w*|\bharness\w*|\bshowcas\w*|\bunderscor\w*",
    re.I)
LONG_DASH = re.compile(r"[—–]\s|\s[—–]")
# Türkçe mektuplarda yapay zekâ / şablon kokan klişeler.
AI_TELLS_TR = re.compile(
    r"\btutku\w*|\bdinamik\b|\bsinerji\w*|de[gğ]er katmak|de[gğ]er katabilece\w*|heyecan duy\w*|heyecanl[ıi]y[ıi]m|"
    r"vizyoner|[çc][öo]z[üu]m odakl[ıi]|sonu[çc] odakl[ıi]|kendimi s[üu]rekli geli[şs]tir\w*|"
    r"m[üu]kemmel bir aday|ideal aday|benzersiz|e[şs]siz bir f[ıi]rsat|g[üu][çc]l[üu] bir katk[ıi]",
    re.I)


def _sentences(text: str) -> list:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ\"“])", re.sub(r"\s+", " ", text or "").strip())
    return [p for p in parts if len(p.split()) >= 3]


def ai_style_issues(text: str, check_rhythm: bool = True) -> list:
    """Metindeki "yapay zekâ izi" sorunları. check_rhythm=False: kısa metinler (CV maddesi) için ritim atlanır."""
    issues = []
    tells = list(AI_TELLS.finditer(text or "")) + list(AI_TELLS_TR.finditer(text or ""))
    for m in sorted({m.group(0).lower() for m in tells}):
        issues.append(f"kalıp ifade: {m!r}")
    if LONG_DASH.search(text or ""):
        issues.append("uzun tire (—) var")
    sents = _sentences(text)
    if check_rhythm and len(sents) >= 5:
        lens = [len(s.split()) for s in sents]
        spread = statistics.pstdev(lens) / (statistics.mean(lens) or 1)
        if spread < 0.25:  # insan yazısında cümle uzunlukları çok daha dağınık
            issues.append(f"cümle uzunlukları tekdüze (dağılım {spread:.2f})")
        starts = [s.split()[0].lower().strip('"“') for s in sents]
        for a, b, c in zip(starts, starts[1:], starts[2:]):
            if a == b == c:
                issues.append(f"üç cümle art arda {a!r} ile başlıyor")
                break
    return issues
