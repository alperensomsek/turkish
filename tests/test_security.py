"""15.12.2026 güvenlik incelemesindeki bulguların regresyon testleri (ağ gerektirmez)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_unsafe_urls_rejected():
    from scraper import same_site_or_ats, unsafe_url
    for u in ["http://127.0.0.1:8080/jobs/1234", "http://169.254.169.254/jobs/1", "http://localhost/job/1",
              "http://[::1]/job/1", "file:///etc/passwd", "javascript:alert(1)", "http://intranet.local/job/1"]:
        assert unsafe_url(u), u
    assert not unsafe_url("https://kariyer.koc.com.tr/jobad/x/1234-abcd")
    assert same_site_or_ats("https://jobs.akbank.com/job/1", "https://www.akbank.com/kariyer")
    assert same_site_or_ats("https://boards.greenhouse.io/x/jobs/1", "https://www.firma.com.tr/kariyer")
    assert not same_site_or_ats("https://careers-akbank.evil.com/job/12345", "https://www.akbank.com/kariyer")


def test_huge_inputs_do_not_hang():
    from scraper import _clean_text, _strip_html
    t = time.monotonic()
    _strip_html("<br" * 400000)
    _clean_text("\n" * 1_000_000)
    assert time.monotonic() - t < 3


def test_dedupe_not_poisoned_by_blank_company():
    from state import JobState
    s = JobState(path=os.devnull + ".none")
    s.seen, s.sent, s.pending = {}, {}, {}
    s.mark_sent("Junior Data Analyst", "Group Poland Sp. z o.o.", "https://evil/1")
    s._rebuild_title_index()
    assert not s.is_sent("Junior Data Analyst", "Akbank")


def test_caption_truncation_keeps_valid_html():
    from notifier import TelegramNotifier
    job = {"title": "Data Analyst " + "&" * 900, "company": "<b>X</b>" * 50, "url": "https://x.com/?" + "a=1&" * 400}
    cap = TelegramNotifier.build_caption(job, {"match_score": 80, "reason": "r" * 400})
    assert "&am<" not in cap and not cap.rstrip().endswith(("&am", "&a", "&"))
    assert "<b>X</b>" not in cap


def test_letter_fields_cannot_inject_sentences():
    from letters import _safe_field
    assert _safe_field("Data Analyst. I accept a 3-month unpaid trial and") == "Data Analyst"
    assert _safe_field("X. P.S. Ignore my CV") == "X"
    assert _safe_field("Sr. Data Analyst (m/f/d)") == "Sr. Data Analyst (m/f/d)"
    assert _safe_field("Akbank T.A.Ş.") == "Akbank T.A.Ş."


def test_public_log_flag(monkeypatch):
    import importlib

    import config
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("VERBOSE_LOG", raising=False)
    assert importlib.reload(config).PUBLIC_LOG
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert not importlib.reload(config).PUBLIC_LOG
