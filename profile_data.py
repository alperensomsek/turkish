"""Aday profili (TÜRKİYE): CV-Alperen-Simsek.pdf (31 Aralık 2026 CV'si); konum/şehirler Türkiye'ye göre.
CV'de olmayan eski iddialar (OCR/%90, %97,5, 20+ kişiye mentorluk, Power BI dashboard'ları) çıkarıldı.

Eşleştirme (matcher.py), cover letter (letters.py) ve ilana özel CV (cv_builder.py) yalnızca
buradaki bilgileri kullanır. CV değişirse SADECE bu dosyayı güncelle. Buraya CV'de olmayan bir iddia
(rakam, araç, unvan) yazma: mektupta ve CV'de senin imzanla çıkar.
İletişim bilgileri koda yazılmaz: .env (yerel) ya da GitHub Secrets'tan okunur,
böylece repo public olsa bile e-posta/telefon görünmez.
"""
import os

from dotenv import load_dotenv

load_dotenv()

NAME = "Alperen Osman Simsek"
ASSISTANT_NAME = "ALgpt"  # yalnızca Telegram/log; mektuplarda geçmez
EMAIL = os.getenv("CANDIDATE_EMAIL", "")
PHONE = os.getenv("CANDIDATE_PHONE", "")
LINKEDIN = os.getenv("CANDIDATE_LINKEDIN", "")
GITHUB = os.getenv("CANDIDATE_GITHUB", "alperenosmansimsek.github.io")  # CV'deki portfolyo sitesi
# CV başlığındaki adres satırı (ör. "00000, Bursa, Turkiye"); posta kodu public repoda görünmesin diye env'de.
LOCATION = os.getenv("CANDIDATE_LOCATION", "Bursa, Turkiye")
# Çalışılabilecek şehirler (mektupta ve konum filtresinde): location_filter.py ile aynı.
WORK_CITIES = "Istanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir or Kütahya"

# Model bu metni ilanlarla karşılaştırır (İngilizce, kısa ve yoğun tut).
SUMMARY = (
    "Analytical professional with 2 years of compliance, audit and risk experience at Amazon as Compliance "
    "Associate, a Master of Science in Computer Science (GPA 4.75/5.0) and a Bachelor of Science in Mathematics. "
    "Reviewed and classified 1,000+ products per month against EMEA/US marketplace regulations, safety standards and "
    "policies; analyzed large, complex datasets in Python for actionable insights; root cause analysis (5 Whys) of "
    "recurring audit errors with stakeholders and vendors; internal browser-based automation workflow to reduce "
    "risks; reporting on 400+ documents with 10+ cross-functional colleagues. Chrome extension with JavaScript and AI "
    "tools: 99% keyword accuracy, manual review time from 5-10 minutes to 10-15 seconds per case. Data engineering "
    "project: ETL pipeline with Python, FastAPI and Databricks medallion layers, pytest. Process improvement, "
    "business operations, risk management, quality assurance, data validation. SQL, Excel (VBA, macros, VLOOKUP, "
    "pivot tables), Power BI, JavaScript, AI tools, AI-assisted development, prompt engineering, Agile/Kanban; "
    "Git/GitHub, VS Code, Jira, CI/CD, PowerApps, PowerPoint, ChatGPT, Claude Code. Junior to mid-level analyst, "
    "specialist or associate. English B2 (advanced), Turkish native, Polish A2."
)

# İdeal iş tanımları: ilan bunlardan birine ne kadar benziyorsa o kadar uygun.
TARGET_ROLES = [
    "Compliance Analyst / Compliance Specialist: compliance checks, policy controls, audits, reporting.",
    "Product Compliance / Policy Specialist: reviewing products against regulations, safety standards and policies.",
    "Risk Analyst: risk team support, controls, audit error analysis, risk reporting, KYC/AML screening.",
    "Operations Analyst: analyze operational data, improve workflows and procedures, reporting in Excel and Power BI.",
    "Process Improvement Specialist: root cause analysis, error rate reduction, workflow automation, service "
    "quality.",
    "Data Analyst / Business Analyst: SQL, Python, Power BI dashboards, data analysis and insights for stakeholders.",
    "Quality Analyst / Quality Assurance Specialist: quality audits, policy and safety reviews, error analysis, data "
    "validation.",
    "Automation / QA Automation Specialist: Python scripts, test automation, workflow automation, browser "
    "automation.",
    "Turkish-speaking specialist: customer, operations or content role requiring native Turkish and English.",
    "Junior Python Developer: Python, JavaScript, AI-assisted development, automation tools, Git.",
    # Türkçe ilanlar için aynı hedef roller (çok dilli model Türkçe ilanı bunlarla da karşılaştırır)
    "Uyum Uzmanı / Uyum Analisti: mevzuata ve iç politikalara uyum, kontroller, denetimlere destek, raporlama.",
    "Risk Analisti / İç Kontrol Uzmanı: risk analizi, iç kontrol, denetim bulguları, MASAK / suç gelirleri, raporlama.",
    "Veri Analisti / İş Analisti: SQL, Python, Power BI ile veri analizi, raporlama ve dashboard hazırlama.",
    "Süreç Geliştirme Uzmanı: kök neden analizi, süreç iyileştirme, hata oranlarının azaltılması, otomasyon.",
    "Kalite Güvence Uzmanı: kalite kontrol ve denetimler, hata analizi, raporlama, veri doğrulama.",
    "Operasyon Analisti / Uzmanı: operasyonel verilerin analizi, iş akışlarının iyileştirilmesi, Excel ve raporlama.",
    "Otomasyon / Test Otomasyon Uzmanı: Python ile otomasyon, test otomasyonu, iş akışı otomasyonu.",
]

# CV'deki beceriler (ilanla kesişimi "Matches" olur). Küçük harf, ilanda geçen yazımıyla.
# Yalnızca CV'de (deneyim, proje, beceri, sertifika) geçenler; "Learning" satırı (pandas, NumPy) sayılmaz.
CV_SKILLS = {
    "python", "sql", "javascript", "git", "github", "vs code", "jira", "powerapps", "powerpoint",
    "power bi", "dashboards", "data visualization", "excel", "vba", "macros", "pivot tables", "vlookup",
    "microsoft office", "ci/cd", "root cause analysis", "5 whys", "compliance", "audit", "auditing",
    "data analysis", "reporting", "process improvement", "quality assurance", "risk management", "data validation",
    "automation", "agile", "kanban", "sop", "prompt engineering", "ai", "llm", "market research",
    "chatgpt", "claude code", "english", "turkish", "mathematics", "etl", "fastapi", "databricks", "pytest",
}

# İlanlarda aranacak beceri sözlüğü (CV'de olmayanlar "Asks for" = eksik olarak gösterilir).
SKILL_VOCAB = CV_SKILLS | {
    "tableau", "looker", "qlik", "alteryx", "sas", "spss", "r", "snowflake", "spark", "airflow", "dbt",
    "bigquery", "azure", "aws", "gcp", "docker", "kubernetes", "terraform", "linux", "bash", "selenium",
    "playwright", "cypress", "postman", "rest api", "api", "servicenow", "confluence", "salesforce", "sap",
    "oracle", "java", "c#", ".net", "c++", "react", "angular", "typescript", "node.js", "scrum", "six sigma",
    "lean", "kaizen", "capa", "kpi", "sla", "pareto", "power query", "kyc", "aml", "gdpr", "sox",
    "iso 27001", "internal audit", "machine learning", "pandas", "numpy", "data warehouse", "jupyter",
    "accounting", "ifrs", "statistics", "quality control", "polish", "german", "fastapi",
    "databricks", "etl", "pytest", "html", "css", "risk assessment", "android", "kotlin", "android studio",
    "pivot tables", "vlookup",
}

# Cover letter'da kanıt olarak kullanılacak başarılar (üçüncü şahıs; model eşleştirmesi için).
# EVIDENCE_SHORT, EVIDENCE_FIRST, EVIDENCE_TAGS ve ACHIEVEMENT_WEIGHTS bu listeyle AYNI SIRADA olmalı.
ACHIEVEMENTS = [
    "At Amazon he reviewed and classified 1,000+ products per month against EMEA/US marketplace-specific "
    "regulations, safety standards and Amazon policies to protect clients' and sellers' safety.",
    "At Amazon he analyzed large, complex datasets in Python to generate actionable insights and applied Root Cause "
    "Analysis (5 Whys) to identify recurring audit errors for stakeholder and vendor relations.",
    "At Amazon he developed an internal browser-based automation workflow to reduce risks, collaborated with 10+ "
    "cross-functional team members on reporting for 400+ documents, and was recognized with Employee of the Month "
    "twice.",
    "He built the Multi-Text Keyword Highlighter, a Chrome extension written with JavaScript and AI tools that reached "
    "99% keyword accuracy with data validation and cut manual review time from 5-10 minutes to 10-15 seconds per "
    "case; he coordinated 3+ sprint-style meetings with 5+ colleagues using SOP documentation.",
    "In the Data Klub data engineering community he is building an end-to-end ETL pipeline with Python, FastAPI and "
    "bronze/silver/gold (medallion) layers on Databricks that ingests 1,000+ daily housing listings, with automated "
    "rate limiting, price-history tracking and pytest unit tests, in an agile remote team.",
    "As a Data Analyst intern at DenizBank he built 5+ reports using Excel (Pivot Tables, VLOOKUP), conducted market "
    "research on sales for Retail & SME banking teams and ran 20+ communication and customer service surveys.",
    "At university he was Student Representative of the Department of Mathematics and President of the Mathematics "
    "Students Society.",
]
# Seçimde öncelik: Amazon deneyimi > projeler > staj > gönüllülük (benzerliğe eklenir).
ACHIEVEMENT_WEIGHTS = [0.05, 0.05, 0.05, 0.04, 0.02, -0.02, -0.06]

# Eşleştirmede kullanılan kısa kanıtlar (model bunları ilanın şart cümleleriyle karşılaştırır).
EVIDENCE_SHORT = [
    "Amazon: reviewed and classified 1,000+ products per month against EMEA/US regulations, safety standards and "
    "policies; product compliance.",
    "Amazon: analyzed large, complex datasets in Python for actionable insights; Root Cause Analysis (5 Whys) of "
    "recurring audit errors with stakeholders and vendors.",
    "Amazon: internal browser-based automation workflow to reduce risks; reporting on 400+ documents with 10+ "
    "cross-functional colleagues; Employee of the Month twice.",
    "Chrome extension in JavaScript with AI tools: 99% keyword accuracy with data validation, manual review time per "
    "case from 5-10 minutes to 10-15 seconds; sprint-style meetings with SOP documentation.",
    "Data engineering project: end-to-end ETL pipeline in Python, FastAPI and Databricks medallion layers, 1,000+ "
    "listings a day, rate limiting, pytest unit tests, agile remote team.",
    "DenizBank (Data Analyst intern): 5+ Excel reports with Pivot Tables and VLOOKUP, market research on sales for "
    "Retail & SME banking; 20+ customer service surveys.",
    "University: student representative of the mathematics department; president of the mathematics students "
    "society.",
]

# Her kanıtın konusu (kelime kökleri, ACHIEVEMENTS ile aynı sırada). İlandaki şart cümlesi bu köklerden
# birini içermiyorsa eşleşme için çok yüksek anlamsal benzerlik gerekir: zayıf eşleşme hiç yoktan kötüdür.
EVIDENCE_TAGS = [
    ["complian", "regulat", "polic", "safety", "review", "classif", "standard", "product", "marketplace"],
    ["python", "analy", "data", "insight", "root cause", "stakeholder", "vendor", "audit", "error", "risk"],
    ["automat", "workflow", "risk", "report", "document", "cross-functional", "collaborat", "team", "tool",
     "process", "improv"],
    ["automat", "javascript", "keyword", "manual review", "accura", "validat", "tool", "review", "efficien", "sop",
     "quality"],
    ["etl", "pipeline", "databricks", "fastapi", "data engineer", "pytest", "test", "ingest", "agile", "python"],
    ["excel", "report", "sales", "survey", "customer", "bank", "market research", "sme", "retail", "vlookup", "pivot"],
    ["communicat", "student", "organi", "meeting", "represent", "lead"],
]

# Mektupta kullanılan, BİRİNCİ TEKİL şahısla yazılmış kanıtlar (ACHIEVEMENTS ile aynı sırada).
# Mektubu Alperen imzalıyor: buradaki her cümle CV'de doğrulanabilir olmalı.
EVIDENCE_FIRST = [
    "At Amazon I reviewed and classified more than 1,000 products a month against EMEA and US marketplace "
    "regulations, safety standards and Amazon policies, to keep clients and sellers safe.",
    "Working with large, complex datasets in Python, I looked for insights the team could act on, and used root "
    "cause analysis (5 Whys) with stakeholders and vendors to track down audit errors that kept coming back.",
    "To reduce risks, I developed an internal browser-based automation workflow and worked with more than 10 "
    "colleagues from other teams on reporting for 400+ documents. That work earned me Employee of the Month twice.",
    "One thing I'm proud of is a Chrome extension I wrote with JavaScript and AI tools. It reached 99% keyword "
    "accuracy, and manual review time per case went from 5-10 minutes to 10-15 seconds.",
    "Right now I'm building an end-to-end ETL pipeline with a remote team in the Data Klub community: Python, FastAPI "
    "and medallion layers on Databricks for 1,000+ housing listings a day, tested with pytest.",
    "As a data analyst intern at DenizBank I built 5+ Excel reports with pivot tables and VLOOKUP, did market "
    "research on sales for the retail and SME banking teams and ran more than 20 customer service surveys.",
    "At university I was the student representative of the mathematics department and president of the mathematics "
    "students society.",
]

# Türkçe ilanlara yazılan mektuplar için EVIDENCE_FIRST'ün birebir Türkçesi (AYNI SIRADA, aynı rakamlar).
EVIDENCE_FIRST_TR = [
    "Amazon'da her ay 1.000'den fazla ürünü EMEA ve ABD pazar yeri mevzuatına, güvenlik standartlarına ve şirket "
    "politikalarına göre inceleyip sınıflandırdım; amacımız hem müşteriyi hem satıcıyı korumaktı.",
    "Büyük ve karmaşık veri setlerini Python ile analiz edip işe yarar sonuçlar çıkardım; tekrar eden denetim "
    "hatalarının kök nedenini paydaşlar ve tedarikçilerle birlikte 5 Neden yöntemiyle buldum.",
    "Riskleri azaltmak için şirket içi, tarayıcı tabanlı bir otomasyon akışı geliştirdim ve farklı ekiplerden 10'dan "
    "fazla çalışma arkadaşımla 400'ü aşkın doküman üzerinde raporlama yaptım. Bu çalışmalar bana iki kez Ayın Çalışanı "
    "ödülü getirdi.",
    "JavaScript ve yapay zekâ araçlarıyla yazdığım Chrome eklentisi %99 anahtar kelime doğruluğuna ulaştı; vaka başına "
    "manuel inceleme süresi 5-10 dakikadan 10-15 saniyeye indi.",
    "Data Klub topluluğunda, uzaktan çalışan bir ekiple Python, FastAPI ve Databricks üzerinde madalyon "
    "katmanlarıyla günde 1.000'den fazla konut ilanını işleyen uçtan uca bir ETL hattı geliştiriyorum; testleri "
    "pytest ile yazıyoruz.",
    "DenizBank'ta veri analisti stajyeri olarak Excel (Pivot Tablo, DÜŞEYARA) ile 5'ten fazla rapor hazırladım, "
    "Bireysel ve KOBİ bankacılığı ekipleri için satış üzerine pazar araştırması yaptım ve 20'den fazla müşteri "
    "hizmetleri anketi yürüttüm.",
    "Üniversitede Matematik Bölümü öğrenci temsilciliği ve Matematik Öğrenci Topluluğu başkanlığı yaptım.",
]
EDUCATION_TR = ("Varşova'daki University of Economics and Computer Sciences'tan Bilgisayar Bilimleri yüksek lisans "
                "(Master of Science, GPA 4.75/5.0) ve Uludağ Üniversitesi'nden Matematik lisans derecem var.")

UNIVERSITY_MSC = "University of Economics and Computer Sciences in Warsaw"
UNIVERSITY_BSC = "Uludag University"
EDUCATION = f"a Master of Science in Computer Science (GPA 4.75/5.0) from the {UNIVERSITY_MSC} and a Bachelor of " \
            f"Science in Mathematics from {UNIVERSITY_BSC}"

BACKGROUND = (
    f"Alperen holds a Master of Science in Computer Science (GPA 4.75/5.0) from the {UNIVERSITY_MSC} and a Bachelor "
    f"of Science in Mathematics from {UNIVERSITY_BSC}, and spent two years at Amazon Corporate Services Poland as a "
    "Compliance Associate. He speaks English (advanced, B2) and Turkish (native), has elementary Polish (A2), and is "
    "based in Bursa."
)

# ---------------------------------------------------------------------------
# İlana özel CV (cv_builder.py) — CV-Alperen-Simsek.pdf'in BİREBİR içeriği.
# Her madde bir varyant listesidir: ilk varyant CV'deki orijinal cümle, diğerleri AYNI bilgiyi farklı bir
# vurguyla anlatır (compliance/risk, veri, otomasyon/süreç). Varyantlarda yeni araç, rakam ya da iddia YOK;
# her varyant orijinaldeki bütün rakamları ve adları korur (tests/test_rules.py bunu kontrol eder).
# ---------------------------------------------------------------------------
GDPR_CLAUSE = (
    "Wyrażam zgodę na przetwarzanie moich danych osobowych zawartych w moich dokumentach aplikacyjnych dla potrzeb "
    "niezbędnych do realizacji obecnego oraz przyszłych procesów rekrutacyjnych zgodnie z Rozporządzeniem Parlamentu "
    "Europejskiego i Rady (UE) 2016/679 z dnia 27 kwietnia 2016 r. w sprawie ochrony osób fizycznych w związku z "
    "przetwarzaniem danych osobowych i w sprawie swobodnego przepływu takich danych oraz uchylenia dyrektywy 95/46/WE "
    "(RODO)."
)

CV_SUMMARY = (
    "Analytical professional with 2 years of compliance, audit and risk experience at Amazon. Skilled in Python, SQL, "
    "Excel and AI tools for process improvement, business operations and risk management."
)
CV_WORK_PERMIT = ""  # Türkiye CV'sinde çalışma izni satırı yok

CV_EXPERIENCE = [
    {
        "org": "Amazon Corporate Services Poland Sp. z o.o.", "place": "Warsaw, Poland",
        "role": "Compliance Associate", "dates": "10/2024 – 10/2026",
        "bullets": [
            [
                "Reviewed and classified 1,000+ products per month against EMEA/US marketplace-specific regulations, "
                "safety standards and Amazon policies to protect clients' and sellers' safety.",
                # compliance / politika açısı
                "Classified 1,000+ products per month for compliance with EMEA/US marketplace-specific regulations, "
                "safety standards and Amazon policies to protect clients' and sellers' safety.",
                # risk / güvenlik açısı
                "Protected clients' and sellers' safety by reviewing and classifying 1,000+ products per month against "
                "EMEA/US marketplace-specific regulations, safety standards and Amazon policies.",
                # ürün / kalite açısı
                "Checked 1,000+ products per month against EMEA/US marketplace-specific regulations, safety standards "
                "and Amazon policies, classifying each one to protect clients' and sellers' safety.",
            ],
            [
                "Analyzed large, complex datasets in Python to generate actionable insights; applied Root Cause "
                "Analysis (5 Whys) to identify recurring audit errors for stakeholder and vendor relations.",
                # kök neden / denetim açısı
                "Identified recurring audit errors with Root Cause Analysis (5 Whys) for stakeholder and vendor "
                "relations; analyzed large, complex datasets in Python to generate actionable insights.",
                # veri açısı
                "Turned large, complex datasets into actionable insights with Python, and applied Root Cause Analysis "
                "(5 Whys) to identify recurring audit errors for stakeholder and vendor relations.",
                # paydaş açısı
                "Applied Root Cause Analysis (5 Whys) to identify recurring audit errors for stakeholder and vendor "
                "relations, analyzing large, complex datasets in Python to generate actionable insights.",
            ],
            [
                "Developed an internal browser-based automation workflow to reduce risks and collaborated with 10+ "
                "cross-functional team members for reporting on 400+ documents. Recognized with the \"Employee of "
                "the Month\" award twice.",
                # risk açısı
                "Reduced risks by developing an internal browser-based automation workflow, and collaborated with 10+ "
                "cross-functional team members for reporting on 400+ documents. Recognized with the \"Employee of "
                "the Month\" award twice.",
                # raporlama / ekip açısı
                "Collaborated with 10+ cross-functional team members for reporting on 400+ documents and developed an "
                "internal browser-based automation workflow to reduce risks. Recognized with the \"Employee of the "
                "Month\" award twice.",
                # otomasyon / süreç açısı
                "Built an internal browser-based automation workflow to reduce risks, and reported on 400+ documents "
                "with 10+ cross-functional team members. Recognized with the \"Employee of the "
                "Month\" award twice.",
            ],
        ],
    },
    {
        "org": "DenizBank", "place": "Bursa, Turkey",
        "role": "Data Analyst (Intern)", "dates": "07/2022 – 10/2022",
        "bullets": [
            [
                "Built 5+ reports using Excel (Pivot Tables, VLOOKUP) and conducted market research on sales for "
                "Retail & SME banking teams.",
                "Conducted market research on sales for Retail & SME banking teams and built 5+ reports using Excel "
                "(Pivot Tables, VLOOKUP).",
                "Prepared 5+ Excel reports (Pivot Tables, VLOOKUP) and market research on sales for Retail & SME "
                "banking teams.",
            ],
            [
                "Conducted 20+ communication and customer service surveys to reduce operational workload and improve "
                "quality.",
                "Reduced operational workload and improved quality by conducting 20+ communication and customer "
                "service surveys.",
                "Ran 20+ communication and customer service surveys to improve quality and reduce operational "
                "workload.",
            ],
        ],
    },
]

# "__metin__" = italik (CV'deki gibi bölüm adı italik); düz metin kontrollerinde işaretler atılır.
CV_EDUCATION = [
    {"org": UNIVERSITY_MSC, "place": "Warsaw, Poland",
     "role": "Master of Science - __Computer Science__ (GPA: 4.75/5.0) - Full-time", "dates": "03/2024 – 03/2026"},
    {"org": UNIVERSITY_BSC, "place": "Bursa, Turkey", "role": "Bachelor of Science - __Mathematics__",
     "dates": "10/2019 – 06/2023"},
]

CV_VOLUNTEERING = [
    {"org": "Department of Mathematics, Uludag University", "place": "Bursa, Turkey",
     "role": "Student Representative", "dates": "10/2021 – 06/2023", "bullets": []},
    {"org": "Uludag University Mathematics Students Society", "place": "Bursa, Turkey",
     "role": "Community President", "dates": "09/2021 – 07/2022", "bullets": []},
]

CV_PROJECTS = [
    {
        "name": "Data Klub – Data Engineering Community", "dates": "10/2026 – Present",
        "variants": [
            "Engineering an end-to-end ETL pipeline using Python, FastAPI, and bronze/silver/gold (medallion) layers "
            "on Databricks to ingest 1,000+ daily housing listings with automated rate limiting, price-history "
            "tracking and pytest unit testing with an agile (remote) team.",
            "Ingesting 1,000+ daily housing listings through an end-to-end ETL pipeline built with Python, FastAPI, "
            "and bronze/silver/gold (medallion) layers on Databricks, with automated rate limiting, price-history "
            "tracking and pytest unit testing, in an agile (remote) team.",
        ],
    },
    {
        "name": "Multi-Text Keyword Highlighter (Chrome Extension)", "dates": "03/2026 – 06/2026",
        "variants": [
            "Achieved 99% keyword accuracy with data validation using JavaScript and AI tools, cutting manual review "
            "time from 5-10 minutes to 10-15 seconds per case to improve efficiency. Coordinated 3+ sprint-style "
            "meetings with 5+ colleagues using SOP documentation.",
            "Cut manual review time from 5-10 minutes to 10-15 seconds per case with JavaScript and AI tools, "
            "reaching 99% keyword accuracy with data validation. Coordinated 3+ sprint-style meetings with 5+ "
            "colleagues using SOP documentation.",
        ],
    },
]

CV_AWARDS = [
    ("Power BI Dashboard Visualization Techniques & SQL for Data Analysis", "LinkedIn", "11/2026"),
    ("AI Prompt Engineering", "Amazon", "06/2025"),
    ("Honor Student", "Uludag University", "06/2022"),
]

# Beceri satırları: öğeler ilana göre YENİDEN SIRALANIR ama hiçbiri silinmez, yenisi eklenmez.
CV_SKILL_LINES = [
    ("Programming & Data", ["Python (Basic)", "JavaScript", "Excel (VBA/Macros, VLOOKUP)", "SQL", "Power BI"]),
    ("Tools & Platforms", ["Git/GitHub", "VS Code", "Claude Code", "ChatGPT", "PowerApps", "PowerPoint", "Jira",
                           "Microsoft Office"]),
    ("Methodologies", ["Root Cause Analysis (5 Whys)", "AI-assisted development", "Process Improvement", "CI/CD",
                       "Agile/Kanban"]),
    ("Learning (In Progress)", ["Databricks", "Python (Pandas, NumPy)"]),
]

CV_LANGUAGES = [("English", "Advanced (B2)"), ("Turkish", "Native (C2)"), ("Polish", "Elementary (A2)")]
