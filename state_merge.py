"""Gönderilen ilan kayıtlarını hafızanın son sürümlerinden toplar (24.12.2026).

Neden: iki çalışma üst üste binince sonra biten, öncekinin "gönderildi" kayıtlarını
ezebiliyordu; o ilanlar ertesi gün yeniden geliyordu. Bot başlamadan önce bu betik
state.json.enc'in git geçmişindeki son N sürümünü açar ve oradaki tüm gönderim
kayıtlarını (normalize başlık + şirket parmak izi) bugünkü hafızaya ekler.
Bir kez gönderilen ilan, hafıza bir yerde ezilse bile bir daha gönderilmez.

Kullanım (GitHub Actions'ta, checkout fetch-depth >= N):  python state_merge.py [N]
Log'a yalnızca sayı yazılır (repo public): ilan başlığı/şirket yazılmaz.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ENC = "state.json.enc"


def _fernet():
    from cryptography.fernet import Fernet

    return Fernet(os.environ["STATE_KEY"].strip().encode())


def _versions(n: int) -> list[bytes]:
    shas = subprocess.run(["git", "log", f"-n{n}", "--format=%H", "--", ENC],
                          capture_output=True, text=True, check=True).stdout.split()
    out = []
    for sha in shas:
        r = subprocess.run(["git", "show", f"{sha}:{ENC}"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            out.append(r.stdout)
    return out


def merge(current: dict, history: list[dict]) -> tuple[dict, int, int]:
    """history: eskiden yeniye fark etmez. Mevcut kayıtlar korunur, yalnızca eksikler eklenir."""
    sent = dict(current.get("sent", {}))
    seen = dict(current.get("seen", {}))
    added_sent = added_seen = 0
    for old in history:
        for fp, rec in (old.get("sent") or {}).items():
            if fp not in sent:
                sent[fp] = rec
                added_sent += 1
        for url, d in (old.get("seen") or {}).items():
            if url not in seen:
                seen[url] = d
                added_seen += 1
        if "cv_counter" in old:  # CV numarası geri gitmesin
            current["cv_counter"] = max(int(current.get("cv_counter", 0)), int(old["cv_counter"]))
    current["sent"], current["seen"] = sent, seen
    if isinstance(current.get("pending"), dict):  # gönderilmiş ilan kuyrukta beklemesin
        current["pending"] = {k: v for k, v in current["pending"].items() if k not in sent}
    return current, added_sent, added_seen


def main(n: int = 300) -> int:
    if not os.environ.get("STATE_KEY", "").strip() or not os.path.exists(ENC):
        print("Hafıza birleştirme: şifreli hafıza yok, atlandı.")
        return 0
    f = _fernet()
    with open(ENC, "rb") as fh:
        current = json.loads(f.decrypt(fh.read()).decode("utf-8"))
    history = []
    for blob in _versions(n):
        try:
            history.append(json.loads(f.decrypt(blob).decode("utf-8")))
        except Exception:
            pass  # eski anahtarla / bozuk sürüm: atla
    before_cv = current.get("cv_counter")
    merged, added_sent, added_seen = merge(current, history)
    if added_sent or added_seen or merged.get("cv_counter") != before_cv:
        raw = json.dumps(merged, ensure_ascii=False, indent=0, sort_keys=True).encode("utf-8")
        tmp = ENC + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(f.encrypt(raw))
        os.replace(tmp, ENC)
    print(f"Hafıza birleştirme: {len(history)} eski sürüm tarandı, {added_sent} kayıp gönderim kaydı geri eklendi "
          f"(toplam {len(merged['sent'])} gönderilmiş ilan).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 300))
    except Exception as e:  # birleştirme yapılamasa da bot normal hafızasıyla çalışsın
        print(f"::warning::Hafıza birleştirme atlandı ({type(e).__name__}).")
