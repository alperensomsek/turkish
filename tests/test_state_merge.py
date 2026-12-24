import json
import subprocess

import pytest

cryptography = pytest.importorskip("cryptography")
from cryptography.fernet import Fernet  # noqa: E402

import state_merge  # noqa: E402


def test_merge_restores_overwritten_sent_records():
    night = {"sent": {"data analyst|acme": {"date": "2026-12-23"}}, "seen": {"a.com/1": "2026-12-23"}, "cv_counter": 5}
    morning = {"sent": {"bi developer|beta": {"date": "2026-12-24"}}, "seen": {}, "cv_counter": 4,
               "pending": {"data analyst|acme": {}, "x|y": {}}}
    merged, added_sent, added_seen = state_merge.merge(morning, [night])
    assert set(merged["sent"]) == {"data analyst|acme", "bi developer|beta"}
    assert (added_sent, added_seen) == (1, 1)
    assert merged["cv_counter"] == 5
    assert list(merged["pending"]) == ["x|y"]          # zaten gönderilmiş ilan kuyruktan çıkar


def test_merge_keeps_current_record():
    cur = {"sent": {"a|b": {"date": "2026-12-24"}}}
    merged, added, _ = state_merge.merge(cur, [{"sent": {"a|b": {"date": "2026-12-01"}}}])
    assert merged["sent"]["a|b"]["date"] == "2026-12-24" and added == 0


def test_main_reads_git_history(tmp_path, monkeypatch):
    key = Fernet.generate_key()
    f = Fernet(key)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("STATE_KEY", key.decode())
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a],
                                    check=True, capture_output=True)
    git("init", "-q")

    def write(state):
        (tmp_path / "state.json.enc").write_bytes(f.encrypt(json.dumps(state).encode()))

    write({"sent": {}, "seen": {}})
    git("add", "."); git("commit", "-qm", "base")
    write({"sent": {"night job|acme": {"date": "2026-12-23"}}, "seen": {}})       # gece taraması
    git("commit", "-qam", "night")
    write({"sent": {"morning job|beta": {"date": "2026-12-24"}}, "seen": {}})     # sabah, geceyi ezdi
    git("commit", "-qam", "morning")

    assert state_merge.main(30) == 0
    data = json.loads(f.decrypt((tmp_path / "state.json.enc").read_bytes()))
    assert set(data["sent"]) == {"night job|acme", "morning job|beta"}


def test_main_without_key_is_noop(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("STATE_KEY", raising=False)
    assert state_merge.main() == 0
