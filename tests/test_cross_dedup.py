import cross_dedup as cd


def test_key_ignores_noise_and_turkish_letters():
    assert cd.key("Veri Analisti (K/E) - İstanbul", "DenizBank A.Ş.") == cd.key("VERİ ANALİSTİ", "Denizbank")
    assert cd.key("Data Analyst (m/f/d)", "Acme Sp. z o.o.") == cd.key("Data Analyst Remote", "ACME")
    assert cd.key("Data Analyst", "DenizBank") != cd.key("BI Developer", "DenizBank")


def test_disabled_without_key(monkeypatch, tmp_path):
    monkeypatch.delenv("SHARE_KEY", raising=False)
    assert not cd.sent_by_other_bot("Data Analyst", "Acme")
    cd.write_hashes({"x": {"title": "Data Analyst", "company": "Acme"}}, str(tmp_path / "h.txt"))
    assert not (tmp_path / "h.txt").exists()


def test_roundtrip_between_bots(monkeypatch, tmp_path):
    monkeypatch.setenv("SHARE_KEY", "k" * 32)
    path = tmp_path / "h.txt"
    cd.write_hashes({"a": {"title": "Veri Analisti (K/E)", "company": "DenizBank A.Ş."}, "b": {"title": ""}}, str(path))
    lines = path.read_text().split()
    assert len(lines) == 1 and len(lines[0]) == 32 and "deniz" not in path.read_text().lower()

    monkeypatch.setattr(cd, "_fetch", lambda repo: set(lines))
    monkeypatch.setattr(cd, "_loaded_at", 0.0)
    assert cd.sent_by_other_bot("VERİ ANALİSTİ", "Denizbank")
    assert not cd.sent_by_other_bot("BI Developer", "DenizBank")


def test_other_repos_excludes_self(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "alperensomsek/turkish")
    assert cd._others() == ["alperensomsek/alperen", "alperensomsek/remote"]
