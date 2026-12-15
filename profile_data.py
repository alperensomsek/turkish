"""Aday profili (TÜRKİYE): alperen-osman-simsek.pdf (13 Aralık 2026, Türkiye için İngilizce CV) + Alperen'in onayladığı iki ek bilgi
(ürünlerin EMEA/US mevzuatına göre incelenmesi, 20+ kişiye SOP ile mentorluk). Ek bilgiler yalnızca
eşleştirme ve cover letter'da kullanılır; ilana özel CV, CV'nin kendi içeriğine bağlı kalır.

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
GITHUB = os.getenv("CANDIDATE_GITHUB", "github.com/alperenosmansimsek")
# CV başlığındaki adres satırı (ör. "00000, Bursa, Turkiye"); posta kodu public repoda görünmesin diye env'de.
LOCATION = os.getenv("CANDIDATE_LOCATION", "Bursa, Turkiye")
# Çalışılabilecek şehirler (mektupta ve konum filtresinde): location_filter.py ile aynı.
WORK_CITIES = "Istanbul, Kocaeli, Bursa, Ankara, Balıkesir, Eskişehir or Kütahya"

# Model bu metni ilanlarla karşılaştırır (İngilizce, kısa ve yoğun tut).
SUMMARY = (
    "Analytical professional with a Master's in Computer Science (GPA 4.75/5.0), a Bachelor's in Mathematics and "
    "2 years at Amazon as Compliance Associate. Browser-based automation tool that auto-classifies safety policy "
    "violations (audit time from 5-10 minutes to 10-15 seconds per case); analyzed 1,000+ cases monthly in Python; "
    "Power BI dashboards for EMEA/US risk teams; root cause analysis (5 Whys) of recurring audit errors; OCR "
    "translation project across 4+ teams, reporting on 400+ documents, error rates down 90%; product compliance "
    "review against EMEA/US regulations and safety standards; SOP-based mentoring. Process improvement, quality "
    "assurance, risk management, data validation. SQL, Excel (VBA, macros), JavaScript, AI tools, AI-assisted "
    "development, prompt engineering, Agile/Kanban; Git/GitHub, VS Code, Jira, CI/CD, PowerApps, ChatGPT, Claude "
    "Code. Junior to mid-level analyst, specialist or associate. English C1, Turkish native, Polish A2."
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
# Yalnızca CV'de (deneyim, proje, beceri, sertifika) ve onaylı ek bilgilerde geçenler.
CV_SKILLS = {
    "python", "sql", "javascript", "git", "github", "vs code", "jira", "powerapps",
    "power bi", "dashboards", "data visualization", "excel", "vba", "macros",
    "microsoft office", "ci/cd", "root cause analysis", "5 whys", "compliance", "audit", "auditing",
    "data analysis", "reporting", "process improvement", "quality assurance", "risk management", "data validation",
    "ocr", "automation", "agile", "kanban", "sop", "mentoring", "training", "prompt engineering", "ai", "llm",
    "chatgpt", "claude code", "english", "turkish", "mathematics",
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
# İlk ve beşinci madde CV'de yazmayan ama Alperen'in onayladığı ek bilgilerdir (yalnızca mektup/eşleştirme).
ACHIEVEMENTS = [
    "At Amazon he reviewed and classified products against EMEA/US marketplace regulations, safety standards and "
    "Amazon policies to protect customers and sellers.",
    "At Amazon he developed a browser-based automation tool that auto-classifies safety policy violations, cutting "
    "audit time from 5-10 minutes to 10-15 seconds per case, and was recognized with Employee of the Month twice.",
    "At Amazon he analyzed 1,000+ cases monthly in Python and built Power BI dashboards for EMEA/US risk teams, "
    "applying Root Cause Analysis (5 Whys) to resolve recurring audit errors across stakeholders and vendors.",
    "At Amazon he led internal project improvements (OCR translations) across 4+ teams and collaborated with 20+ "
    "cross-functional colleagues on reporting for 400+ documents, which helped to drop error rates by over 90%.",
    "At Amazon he mentored 20+ colleagues on internal processes through SOP-based sessions.",
    "He built the Multi-Text Keyword Highlighter, an Amazon internal Chrome extension written with JavaScript and AI "
    "tools that reached 99% keyword accuracy with data validation, cut the manual review workload by 97.5% and is "
    "used by 20+ peers.",
    "As a Data Analyst intern at DenizBank he built 5+ Excel reports on sales and service quality for Retail & SME "
    "banking teams, saving about 2 hours a week, and conducted 20+ service surveys.",
    "As student representative he handled exam and course documentation and communication for 600+ students, and as "
    "community president he organized sprint-style meetings for 280+ members using Kanban.",
]
# Seçimde öncelik: Amazon deneyimi > proje > staj > gönüllülük (benzerliğe eklenir).
ACHIEVEMENT_WEIGHTS = [0.04, 0.05, 0.05, 0.05, 0.01, 0.03, -0.02, -0.05]

# Eşleştirmede kullanılan kısa kanıtlar (model bunları ilanın şart cümleleriyle karşılaştırır).
EVIDENCE_SHORT = [
    "Amazon: reviewed and classified products against EMEA/US regulations, safety standards and policies; "
    "product compliance.",
    "Amazon: browser-based automation tool auto-classifying safety policy violations; audit time per case from 5-10 "
    "minutes to 10-15 seconds; Employee of the Month twice.",
    "Amazon: analyzed 1,000+ cases monthly in Python; Power BI dashboards for EMEA/US risk teams; Root Cause "
    "Analysis (5 Whys) of recurring audit errors with stakeholders and vendors.",
    "Amazon: led OCR translation improvements across 4+ teams; worked with 20+ cross-functional colleagues on "
    "reporting for 400+ documents; error rates down over 90%.",
    "Amazon: SOP-based mentoring and training of 20+ colleagues on internal processes.",
    "Amazon internal tool: Chrome extension in JavaScript with AI tools, 99% keyword accuracy with data validation, "
    "manual review workload down 97.5%, used by 20+ peers.",
    "DenizBank (Data Analyst intern): 5+ Excel reports on sales and service quality for Retail & SME banking, ~2 "
    "hours saved per week; 20+ customer service surveys.",
    "University: exam/course documentation and communication for 600+ students; Kanban sprint-style meetings for "
    "280+ members.",
]

# Her kanıtın konusu (kelime kökleri, ACHIEVEMENTS ile aynı sırada). İlandaki şart cümlesi bu köklerden
# birini içermiyorsa eşleşme için çok yüksek anlamsal benzerlik gerekir: zayıf eşleşme hiç yoktan kötüdür.
EVIDENCE_TAGS = [
    ["complian", "regulat", "polic", "safety", "review", "classif", "standard", "product", "marketplace"],
    ["automat", "tool", "polic", "safety", "classif", "violation", "audit", "productiv", "efficien", "complian"],
    ["python", "analy", "case", "data", "root cause", "stakeholder", "vendor", "audit", "error", "power bi",
     "dashboard", "report", "risk"],
    ["process", "improv", "project", "ocr", "translat", "document", "report", "error", "quality", "cross-functional",
     "collaborat", "team"],
    ["sop", "mentor", "train", "onboard", "procedure", "knowledge"],
    ["automat", "javascript", "keyword", "content", "manual review", "accura", "validat", "tool", "review"],
    ["excel", "report", "sales", "survey", "customer", "bank", "service quality", "sme", "retail"],
    ["schedul", "document", "communicat", "kanban", "agile", "organi", "meeting", "student"],
]

# Mektupta kullanılan, BİRİNCİ TEKİL şahısla yazılmış kanıtlar (ACHIEVEMENTS ile aynı sırada).
# Mektubu Alperen imzalıyor: buradaki her cümle CV'de (ya da onaylı ek bilgilerde) doğrulanabilir olmalı.
EVIDENCE_FIRST = [
    "At Amazon I reviewed and classified products against EMEA and US marketplace regulations, safety standards "
    "and internal policies, to keep customers and sellers safe.",
    "One thing I'm proud of is a browser-based tool that classifies safety policy violations by itself. Audit "
    "time per case went from 5-10 minutes to 10-15 seconds, and it earned me Employee of the Month twice.",
    "Every month I analysed more than 1,000 cases in Python, built Power BI dashboards for the EMEA and US risk "
    "teams, and used root cause analysis (5 Whys) to fix audit errors that kept coming back.",
    "On an internal OCR translation project I led the improvements across more than four teams. Together with "
    "over 20 colleagues reporting on 400+ documents, we cut error rates by more than 90%.",
    "I also mentored more than 20 colleagues on internal processes through SOP-based sessions.",
    "My Chrome extension, written with JavaScript and AI tools, became an internal tool at Amazon. It reached 99% "
    "keyword accuracy, cut manual review work by 97.5% and is used by more than 20 colleagues.",
    "As a data analyst intern at DenizBank I built 5+ Excel reports on sales and service quality for the retail and "
    "SME banking teams, which saved about two hours a week, and ran more than 20 service surveys.",
    "At university I handled exam and course documentation for more than 600 students and ran Kanban-style "
    "meetings for a society of 280 members.",
]

# Türkçe ilanlara yazılan mektuplar için EVIDENCE_FIRST'ün birebir Türkçesi (AYNI SIRADA, aynı rakamlar).
EVIDENCE_FIRST_TR = [
    "Amazon'da ürünleri EMEA ve ABD pazar yeri mevzuatına, güvenlik standartlarına ve şirket politikalarına göre "
    "inceleyip sınıflandırdım; amacımız hem müşteriyi hem satıcıyı korumaktı.",
    "Güvenlik politikası ihlallerini kendisi sınıflandıran, tarayıcı tabanlı bir otomasyon aracı geliştirdim. Vaka "
    "başına denetim süresi 5-10 dakikadan 10-15 saniyeye indi ve bu çalışma bana iki kez Ayın Çalışanı ödülü getirdi.",
    "Her ay 1.000'den fazla vakayı Python ile analiz ettim, EMEA ve ABD risk ekipleri için Power BI dashboard'ları "
    "hazırladım ve tekrar eden denetim hatalarının kök nedenini 5 Neden yöntemiyle bulup çözdüm.",
    "OCR çevirileriyle ilgili bir iç projede 4'ten fazla ekipte iyileştirmeleri yönettim. 20'den fazla çalışma "
    "arkadaşımla 400'ü aşkın doküman üzerinde raporlama yaptık ve hata oranını %90'ın üzerinde düşürdük.",
    "20'den fazla çalışma arkadaşıma iç süreçler konusunda SOP'lara dayalı eğitimler verdim.",
    "JavaScript ve yapay zekâ araçlarıyla yazdığım Chrome eklentisi Amazon'da şirket içi araç olarak kullanılmaya "
    "başlandı. %99 anahtar kelime doğruluğuna ulaştı, manuel inceleme yükünü %97,5 azalttı ve 20'den fazla kişi "
    "tarafından kullanılıyor.",
    "DenizBank'ta veri analisti stajyeri olarak Bireysel ve KOBİ bankacılığı ekipleri için satış ve hizmet kalitesi "
    "üzerine 5'ten fazla Excel raporu hazırladım; raporlar haftada yaklaşık 2 saat kazandırdı. 20'den fazla hizmet "
    "anketi de yürüttüm.",
    "Üniversitede 600'den fazla öğrencinin sınav ve ders dokümantasyonunu planladım, 280 üyeli bir toplulukta Kanban "
    "yöntemiyle toplantılar düzenledim.",
]
EDUCATION_TR = ("Varşova'daki University of Economics and Computer Sciences'tan Bilgisayar Bilimleri yüksek lisans "
                "(GPA 4.75/5.0) ve Uludağ Üniversitesi'nden Matematik lisans derecem var.")

UNIVERSITY_MSC = "University of Economics and Computer Sciences in Warsaw"
UNIVERSITY_BSC = "Uludag University"
EDUCATION = f"a Master's degree in Computer Science (GPA 4.75/5.0) from the {UNIVERSITY_MSC} and a Bachelor's " \
            f"degree in Mathematics from {UNIVERSITY_BSC}"

BACKGROUND = (
    f"Alperen holds a Master's in Computer Science (GPA 4.75/5.0) from the {UNIVERSITY_MSC} and a Bachelor's in "
    f"Mathematics from {UNIVERSITY_BSC}, and spent two years at Amazon Corporate Services Poland as a Compliance "
    "Associate. He speaks English (C1) and Turkish (native), is improving his Polish (A2), and is based in Bursa."
)

# ---------------------------------------------------------------------------
# İlana özel CV (cv_builder.py) — cv-alperen-simsek.pdf'in BİREBİR içeriği (onaylı ek bilgiler burada YOK).
# Her madde bir varyant listesidir: ilk varyant CV'deki orijinal cümle, diğerleri AYNI bilgiyi farklı bir
# vurguyla anlatır (compliance/risk, veri, otomasyon/süreç). Varyantlarda yeni araç, rakam ya da iddia YOK;
# her varyant orijinaldeki bütün rakamları ve adları korur (tests/test_rules.py bunu kontrol eder).
# ---------------------------------------------------------------------------
GDPR_CLAUSE = (
    "I consent to the processing of my personal data contained in my application documents by the data controller "
    "for the purpose of the recruitment process, in accordance with Article 6(1)(a) of Regulation (EU) 2016/679 "
    "(GDPR). Wyrażam zgodę na przetwarzanie moich danych osobowych na potrzeby procesu rekrutacji (zgodnie z "
    "ustawą z dnia 10 maja 2018 r. o ochronie danych osobowych (Dz.U. z 2018 r. poz. 1000) oraz rozporządzeniem "
    "Parlamentu Europejskiego i Rady (UE) 2016/679 z dnia 27 kwietnia 2016 r. (RODO))."
)

CV_SUMMARY = (
    "Analytical professional with Master's degree in Computer Science and Bachelor's degree in Mathematics, with "
    "2 years of experience at Amazon. Skilled in Python, SQL, Excel and AI tools for process improvement, quality "
    "assurance and risk management."
)
CV_WORK_PERMIT = ""  # Türkiye CV'sinde çalışma izni satırı yok

CV_EXPERIENCE = [
    {
        "org": "Amazon Corporate Services Poland Sp. z o.o.", "place": "Warsaw, Poland",
        "role": "Compliance Associate", "dates": "October 2024 – October 2026",
        "bullets": [
            [
                "Developed a browser-based automation tool that auto-classifies safety policy violations for team "
                "productivity; cut audit time from 5-10 minutes to 10-15 seconds per case. Recognized with Employee "
                "of the Month (×2).",
                "Cut audit time from 5-10 minutes to 10-15 seconds per case by developing a browser-based automation "
                "tool that auto-classifies safety policy violations for team productivity. Recognized with Employee "
                "of the Month (×2).",
                "Automated the classification of safety policy violations with a browser-based tool for team "
                "productivity, cutting audit time from 5-10 minutes to 10-15 seconds per case. Recognized with "
                "Employee of the Month (×2).",
                # compliance / politika açısı
                "Built a browser-based tool that auto-classifies safety policy violations, cutting policy audit time "
                "from 5-10 minutes to 10-15 seconds per case. Recognized with Employee of the Month (×2).",
                # verimlilik / operasyon açısı
                "Raised team productivity with a browser-based automation tool for safety policy violations, which "
                "cut audit time from 5-10 minutes to 10-15 seconds per case. Recognized with Employee of the Month "
                "(×2).",
            ],
            [
                "Analyzed 1,000+ cases monthly in Python and built Power BI dashboards for EMEA/US risk teams, "
                "applying Root Cause Analysis (5 Whys) to resolve recurring audit errors across stakeholders and "
                "vendors.",
                "Resolved recurring audit errors across stakeholders and vendors with Root Cause Analysis (5 Whys), "
                "analyzing 1,000+ cases monthly in Python and building Power BI dashboards for EMEA/US risk teams.",
                "Built Power BI dashboards for EMEA/US risk teams and analyzed 1,000+ cases monthly in Python, "
                "applying Root Cause Analysis (5 Whys) to resolve recurring audit errors across stakeholders and "
                "vendors.",
                # risk / kök neden açısı
                "Traced recurring audit errors back to their root cause with the 5 Whys method (Root Cause "
                "Analysis), working with stakeholders and vendors; analyzed 1,000+ cases monthly in Python and "
                "reported to EMEA/US risk teams through Power BI dashboards.",
                # veri / raporlama açısı
                "Analyzed 1,000+ cases monthly in Python and turned the results into Power BI dashboards for "
                "EMEA/US risk teams; used Root Cause Analysis (5 Whys) with stakeholders and vendors to stop "
                "recurring audit errors.",
            ],
            [
                "Led internal project improvements (OCR translations) across 4+ teams and collaborated with 20+ "
                "cross-functional team members for reporting on 400+ documents, which helped to drop error rates by "
                "over 90%.",
                "Dropped error rates by over 90% by leading internal project improvements (OCR translations) across "
                "4+ teams and collaborating with 20+ cross-functional team members for reporting on 400+ documents.",
                "Collaborated with 20+ cross-functional team members and led internal project improvements (OCR "
                "translations) across 4+ teams for reporting on 400+ documents, helping to drop error rates by over "
                "90%.",
                # kalite / hata oranı açısı
                "Improved the quality of OCR translations in an internal project across 4+ teams; with 20+ "
                "cross-functional team members reporting on 400+ documents, error rates dropped by over 90%.",
                # paydaş / koordinasyon açısı
                "Coordinated 20+ cross-functional team members from 4+ teams on an internal OCR translation "
                "project, including reporting on 400+ documents, which helped to drop error rates by over 90%.",
            ],
        ],
    },
    {
        "org": "DenizBank", "place": "Bursa, Turkey",
        "role": "Data Analyst (Intern)", "dates": "July 2022 – October 2022",
        "bullets": [
            [
                "Built 5+ Excel reports about sales and service quality for Retail & SME banking teams, saving "
                "~2 h/week.",
                "Saved ~2 h/week for Retail & SME banking teams by building 5+ Excel reports about sales and service "
                "quality.",
                "Prepared 5+ Excel reports tracking sales and service quality for Retail & SME banking teams, which "
                "saved them ~2 h/week.",
            ],
            [
                "Conducted 20+ service surveys for customer relations and the sustainability of business operations.",
                "Supported customer relations and the sustainability of business operations by conducting 20+ service "
                "surveys.",
                "Ran 20+ service surveys that fed into customer relations work and the sustainability of business "
                "operations.",
            ],
        ],
    },
]

# "__metin__" = italik (CV'deki gibi bölüm adı italik); düz metin kontrollerinde işaretler atılır.
CV_EDUCATION = [
    {"org": UNIVERSITY_MSC, "place": "Warsaw, Poland",
     "role": "Master’s degree - __Computer Science__ (GPA: 4.75/5.0) - Full-time", "dates": "March 2024 – March 2026"},
    {"org": UNIVERSITY_BSC, "place": "Bursa, Turkey", "role": "Bachelor’s degree – __Mathematics__",
     "dates": "September 2019 – July 2023"},
]

CV_VOLUNTEERING = [
    {
        "org": "Department of Mathematics, Uludag University", "place": "Bursa, Turkey",
        "role": "Student Representative", "dates": "October 2021 – June 2023",
        "bullets": [[
            "Planned exam/course documentation and facilitated communication between 600+ students and "
            "administration.",
            "Facilitated communication between 600+ students and administration and planned exam/course "
            "documentation.",
        ]],
    },
    {
        "org": "Uludag University Mathematics Students Society", "place": "Bursa, Turkey",
        "role": "Community President", "dates": "September 2021 – July 2022",
        "bullets": [[
            "For 280+ members, organized sprint-style meetings with board members using Kanban method for events.",
            "Organized sprint-style meetings with board members using Kanban method for events for 280+ members.",
        ]],
    },
]

CV_PROJECT_NAME = "Multi-Text Keyword Highlighter (Chrome Extension – Amazon Internal Tool):"
CV_PROJECT = [
    "Achieved 99% keyword accuracy with data validation using JavaScript and AI tools, reducing the workload of "
    "manual review workflows by 97.5% to improve efficiency and used by 20+ peers.",
    "Reduced the workload of manual review workflows by 97.5% to improve efficiency, achieving 99% keyword accuracy "
    "with data validation using JavaScript and AI tools; used by 20+ peers.",
    "Written in JavaScript with help from AI tools; data validation keeps keyword accuracy at 99%, manual review "
    "workflows need 97.5% less work, and the tool is used by 20+ peers.",
]

CV_AWARDS = [
    ("Power BI Dashboard Visualization & SQL for Data Analysis", "LinkedIn", "October 2026"),
    ("Employee of the Month (×2)", "Amazon", "2025 - 2026"),
    ("LLM Prompt Engineering & Python", "Amazon", "March 2025"),
    ("Honor Student", "Uludag University", "July 2023"),
]

# Beceri satırları: öğeler ilana göre YENİDEN SIRALANIR ama hiçbiri silinmez, yenisi eklenmez.
CV_SKILL_LINES = [
    ("Programming & Data", ["Python", "SQL", "JavaScript", "Excel (VBA/Macros)", "Claude Code", "Power BI"]),
    ("Tools & Platforms", ["Git/GitHub", "VS Code", "PowerApps", "ChatGPT", "Jira", "Microsoft Office"]),
    ("Methodologies", ["Root Cause Analysis (5 Whys)", "AI-assisted development", "Process Improvement", "CI/CD",
                       "Agile/Kanban"]),
]

CV_LANGUAGES = [("English", "Fluent (C1)"), ("Turkish", "Native (C2)"), ("Polish", "Elementary (A2 - actively developing)")]
