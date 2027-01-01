"""ALgpt Türkiye kuralları (ağ/tarayıcı gerektirmez):  python -m pytest -q"""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyzer import JobAnalyzer  # noqa: E402

TR = ("Şirketimiz için ekibimize katılacak, iş süreçlerinde görev alacak ve ilgili alanında deneyim sahibi olan "
      "çalışma arkadaşları arıyoruz. Veri analizi, raporlama ve süreç iyileştirme konusunda bilgi sahibi olan adaylar. ")
ENG = "We are a growing company. You will work with our compliance and operations colleagues on daily reporting. "


@pytest.fixture(scope="module")
def a():
    return JobAnalyzer()


# --- Şehir filtresi -----------------------------------------------------------
@pytest.mark.parametrize("loc,ok", [
    ("İstanbul (Avr.)", True), ("ISTANBUL", True), ("İstanbul(Asya)", True), ("Gebze, Kocaeli", True),
    ("Nilüfer/Bursa", True), ("Ankara", True), ("Bandırma", True), ("Eskişehir", True), ("Kütahya", True),
    ("Uzaktan / Remote", True), ("Ankara, İzmir +2", True),
    ("İzmir", False), ("Antalya, Türkiye", False), ("Sakarya", False), ("Remote - Germany", False),
    ("Warsaw, Poland", False),
])
def test_city_filter(loc, ok):
    from location_filter import location_reject
    assert (location_reject({"location": loc}) == "") == ok


def test_city_from_description():
    from location_filter import location_reject
    assert location_reject({"location": "Türkiye", "description": "Lokasyon: Konya fabrikamız"})
    assert location_reject({"location": "Türkiye", "description": "Çalışma yeri: Maslak ofisimiz"}) == ""
    assert location_reject({"location": "", "description": "Tamamen uzaktan çalışma"}) == ""


# --- Başlık: kıdem / staj -----------------------------------------------------
@pytest.mark.parametrize("title,rejected", [
    ("Kıdemli Veri Analisti", True), ("Satış Müdürü", True), ("İK Yöneticisi", True), ("Uzun Dönem Stajyer", True),
    ("Senior Data Analyst", True), ("Ekip Lideri", True), ("Compliance Manager", True), ("Team Lead Operations", True),
    ("Uyum Uzmanı", False), ("Veri Analisti", False), ("Junior Compliance Analyst", False),
    ("Süreç Geliştirme Uzman Yardımcısı", False), ("Yönetici Adayı (MT)", False),
])
def test_title_prefilter(a, title, rejected):
    assert bool(a.title_prefilter(title)) == rejected


# --- Dil, yıl, teknoloji ------------------------------------------------------
@pytest.mark.parametrize("title,desc,rejected", [
    ("Veri Analisti", TR + "İyi derecede Almanca bilen.", True),
    ("Veri Analisti", TR + "Almanca bilmek tercih sebebidir.", False),
    ("Veri Analisti", TR + "İyi derecede İngilizce bilen.", False),
    ("Data Analyst", ENG * 3 + "Fluent German required.", True),
    ("Veri Analisti", TR + "En az 7 yıl deneyimli.", True),
    ("Veri Analisti", TR + "En az 5 yıl deneyimli.", False),
    ("Veri Analisti", TR + "3-5 yıllık iş tecrübesine sahip.", False),
    ("Yazılım Uzmanı", TR + "Java ve Spring Boot bilgisi.", True),
    ("Business Analyst", ENG * 3 + "SAP S/4HANA experience.", True),
])
def test_hard_rules(a, title, desc, rejected):
    job = {"title": title, "description": desc, "location": "İstanbul", "company": "Turkcell"}
    assert bool(a.hard_reject(job)) == rejected, a.hard_reject(job)


def test_other_language_posting_rejected(a):
    es = ("Buscamos un analista de datos para nuestra empresa en Estambul. Requisitos: experiencia con SQL y Python, "
          "nivel avanzado de Excel, capacidad de trabajar en equipo y orientación a resultados. Ofrecemos contrato "
          "indefinido, salario competitivo y formación continua para todos nuestros empleados en la oficina central. ")
    job = {"title": "Analista de datos", "description": es * 2, "location": "İstanbul", "company": "Turkcell"}
    assert "not in English/Turkish" in a.hard_reject(job)
    tr = {"title": "Veri Analisti", "description": TR * 3, "location": "İstanbul", "company": "Turkcell"}
    assert a.hard_reject(tr) == ""


# --- Büyük şirket filtresi ----------------------------------------------------
@pytest.mark.parametrize("company,big", [
    ("KOÇ SİSTEM BİLGİ VE İLETİŞİM HİZMETLERİ A.Ş.", True), ("Trendyol Group", True), ("Akbank T.A.Ş.", True),
    ("ETİ GIDA SAN. VE TİC. A.Ş.", True), ("Siemens Sanayi ve Ticaret A.Ş.", True), ("DenizBank", True),
    ("DEVA Holding A.Ş.", True), ("Pınar Süt", True), ("Kale Grubu", True),
    ("Gizli Firma", False), ("Yılmaz Danışmanlık Ltd. Şti.", False), ("ABC Tekstil", False),
    ("Kale Danışmanlık", False), ("Network Danışmanlık", False), ("", False),
])
def test_big_company(company, big):
    from big_companies import is_big_company
    assert is_big_company(company) == big


def test_small_company_rejected_only_on_job_boards(a):
    job = {"title": "Veri Analisti", "description": TR * 3, "location": "İstanbul", "company": "ABC Danışmanlık"}
    assert "Not a large company" in a.hard_reject(job)
    assert a.hard_reject({**job, "company_site": True}) == ""      # şirketin kendi kariyer sayfası


def test_relevant_postings_score_high(a):
    ok_tr = {"title": "Uyum Uzmanı", "location": "İstanbul", "company": "Akbank",
             "description": TR + "Mevzuata uyumun takibi, iç kontrol, SQL ve Python ile veri analizi, Power BI "
                                 "raporlama. İyi derecede İngilizce."}
    bad_tr = {"title": "Satış Temsilcisi", "location": "İstanbul", "company": "Akbank",
              "description": TR + "Sahada müşteri ziyaretleri, satış hedefleri, B sınıfı ehliyet."}
    assert a.evaluate_job(ok_tr)["match_score"] >= 70
    assert a.evaluate_job(bad_tr)["match_score"] < 65


# --- Kaynaklar ----------------------------------------------------------------
def test_sources():
    from company_sites import BIG_COMPANY_NAMES, COMPANY_CAREER_SITES
    from scraper import ALL_JOB_LINKS
    assert len(COMPANY_CAREER_SITES) >= 500 and len(BIG_COMPANY_NAMES) >= 700
    links = [u for k, v in ALL_JOB_LINKS.items() if k not in ("companies", "boards") for u in v]
    assert any("kariyer.net/is-ilanlari?ct=34,82,6,16,41,10,26,43" in u for u in links)
    assert all("102105699" in u for u in links if "linkedin.com" in u)               # LinkedIn: Türkiye
    assert not any(re.search(r"warsaw|warszawa|pracuj|poland", u, re.I) for u in links)


def test_kariyer_net_card_parsing():
    import scraper
    html = ('<a href="/is-ilani/akbank-uyum-uzmani-4600001" class="k-ad-card"><span>Uyum Uzmanı</span>'
            '<span class="material-icons">accessible</span><span>Akbank</span><span>İstanbul(Avr.)</span></a>'
            '<a href="/is-ilanlari">Tümü</a>')
    orig = scraper._http_get
    scraper._http_get = lambda url: html
    try:
        cards = scraper.http_search_cards("https://www.kariyer.net/is-ilanlari?kw=uyum", "kariyer.net")
    finally:
        scraper._http_get = orig
    assert len(cards) == 1 and cards[0]["url"].endswith("-4600001")
    assert cards[0]["card"].split("\n") == ["Uyum Uzmanı", "Akbank", "İstanbul(Avr.)"]
    job = scraper._job_from_card(cards[0])
    assert job["title"] == "Uyum Uzmanı" and job["company"] == "Akbank" and "İstanbul" in job["city"]


# --- CV ve mektup -------------------------------------------------------------
CV_JOBS = [
    {"url": "1", "title": "Uyum Uzmanı", "company": "Akbank",
     "description": TR + "Mevzuat ve iç kontrol, denetimlere destek, Power BI raporlama. İyi derecede İngilizce."},
    {"url": "2", "title": "Veri Analisti", "company": "Trendyol", "description": TR + "SQL, Python, dashboard."},
    {"url": "3", "title": "Process Automation Specialist", "company": "Arçelik",
     "description": ENG * 2 + "Python, JavaScript, automation of manual workflows. Fluent English."},
]


@pytest.mark.parametrize("job", CV_JOBS)
def test_cv_for_turkey(job):
    from cv_builder import build_cv, cv_prose, verify_cv
    from style_check import ai_style_issues
    cv = build_cv(job, ["python", "sql"])
    assert verify_cv(cv) == []
    assert "work permit" not in cv["summary"].lower()                    # Türkiye CV'sinde izin satırı yok
    assert ai_style_issues(cv_prose(cv), check_rhythm=False) == []
    if re.search(r"english|ingilizce", job["description"], re.I):
        assert re.match(r"(Advanced English|Works in English)", cv["summary"])


def test_cv_pdf_single_page(tmp_path):
    from pypdf import PdfReader
    from cv_builder import write_cv_pdf
    for i, job in enumerate(CV_JOBS, 1):
        path = write_cv_pdf(job, i, out_dir=str(tmp_path))
        assert len(PdfReader(path).pages) == 1


def test_letter_for_turkey(a, tmp_path):
    from letters import build_letter, letter_text, verify_letter_pdf, write_letter_pdf
    from style_check import ai_style_issues
    for i, job in enumerate(CV_JOBS):
        job = {**job, "site": "kariyer", "location": "İstanbul", "url": f"https://x/{i}"}
        r = a.evaluate_job(job)
        L = build_letter(job, r, a.matcher)
        text = letter_text(L)
        assert "work permit" not in text and "in Poland" not in text
        assert "Bursa" in L["opening"]
        assert ai_style_issues(text) == [], text
        pdf = write_letter_pdf(job, r, a.matcher, out_dir=str(tmp_path))
        assert verify_letter_pdf(pdf, L) == []


def test_turkish_posting_gets_turkish_letter(a):
    from letters import build_letter, letter_text, posting_is_turkish
    from style_check import ai_style_issues
    job = {"url": "tr1", "site": "kariyer", "location": "Bursa", "title": "Süreç Geliştirme Uzmanı", "company": "Tofaş",
           "description": TR + "Kök neden analizi, süreç iyileştirme, otomasyon fırsatlarının belirlenmesi, ileri düzey "
                               "Excel, SQL, Python ve raporlama."}
    assert posting_is_turkish(job) and not posting_is_turkish(CV_JOBS[2])
    L = build_letter(job, a.evaluate_job(job), a.matcher)
    text = letter_text(L)
    assert L["lang"] == "tr" and text.startswith("Sayın Tofaş İşe Alım Ekibi,") and "Saygılarımla," in text
    assert "Kariyer.net'te" in text and "Bursa" in text
    assert "iş arama" not in text and "%90" not in text and "%97" not in text   # araç anılmaz, eski iddia yok
    assert not re.search(r"root cause analysis|automation|Dear|Kind regards", text)
    assert not L["achievements"][0].startswith("Ayrıca")
    assert ai_style_issues(text) == [], text
    for fact in ["5-10 dakikadan 10-15 saniyeye", "1.000'den fazla", "400'ü aşkın", "%99"]:  # rakamlar CV ile aynı
        assert any(fact in e for e in __import__("profile_data").EVIDENCE_FIRST_TR)


# --- Merdiven altı filtresi (14.12.2026): listede olmayan büyük şirketler artık elenmez ---------------
@pytest.mark.parametrize("company,rejected", [
    ("AXA Türkiye", False), ("Alstom", False), ("Eaton", False), ("IQVIA", False), ("MUFG", False),
    ("iGA Istanbul Airport", False), ("Akbank T.A.Ş.", False),
    ("Gizli Şirket", True), ("Confidential", True), ("Unknown", False), ("", False), ("OSTİM OSB İstihdam Ofisi", True),
    ("Maya Okulları", True), ("ABC Tekstil Ltd. Şti.", True), ("Mert Teşvik Danışmanlık", True), ("Jobgether", True),
])
def test_small_company_reason(company, rejected):
    from big_companies import small_company_reason
    assert bool(small_company_reason(company)) == rejected


def test_kariyer_generic_listing_not_followed():
    from scraper import find_listing_link
    anchors = [("https://www.kariyer.net/is-ilanlari", "Tüm iş ilanları")]
    assert find_listing_link(anchors, "https://www.firma.com.tr/kariyer") == ""
    anchors = [("https://www.kariyer.net/firma-profil/sodexo-10807-877", "Açık pozisyonlar")]
    assert find_listing_link(anchors, "https://www.firma.com.tr/kariyer").endswith("877")


def test_new_boards():
    from scraper import ALL_JOB_LINKS
    boards = " ".join(ALL_JOB_LINKS["boards"])
    for host in ["toptalent.co", "youthall.com", "anbeankampus.co", "coderspace.io", "abprojeyonetimi.com",
                 "techcareer.net/jobs", "f_SAL="]:
        assert host in boards
