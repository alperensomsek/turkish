from __future__ import annotations

import html
import json
import os
import time

import requests

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

CAPTION_LIMIT = 1024  # Telegram'ın dosya açıklaması sınırı


def _place(job: dict) -> str:
    """Telegram'da gösterilecek konum: şehir, yoksa ilanın konum alanı (scraper'ın yer tutucusu değil)."""
    city = (job.get("city") or "").strip()
    if city and city.lower() not in {"warsaw / remote", "türkiye", "turkey"}:
        return city
    loc = (job.get("location") or "").split("|")[0].strip()
    return loc or "Türkiye"


class TelegramNotifier:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run or not (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)
        if self.dry_run and not dry_run:
            print("⚠️ TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID yok → mesajlar sadece konsola yazılacak.")
        self.base = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

    def _post(self, method: str, data: dict, files: dict | None = None, attempts: int = 5) -> bool:
        """429'da Telegram'ın söylediği süre kadar bekler, 5xx/bağlantı hatasında tekrar dener."""
        from schedule_window import quiet_now
        if quiet_now():  # gece gelen mesajlar telefonu çaldırmasın
            data = {**data, "disable_notification": "true"}
        for attempt in range(1, attempts + 1):
            try:
                if files:
                    for f in files.values():
                        f[1].seek(0)
                res = requests.post(f"{self.base}/{method}", data=data, files=files, timeout=60)
                if res.status_code == 200:
                    return True
                if res.status_code == 429:
                    wait = res.json().get("parameters", {}).get("retry_after", 5)
                    print(f"   ⏳ Telegram rate-limit, {wait}s bekleniyor")
                    time.sleep(wait + 1)
                    continue
                if res.status_code >= 500:
                    time.sleep(3 * attempt)
                    continue
                print(f"   ⚠️ Telegram hatası ({res.status_code}): {res.text[:200]}")
                return False
            except requests.RequestException as e:
                # Hata metni istek URL'sini (içinde bot token'ı) içerebilir: token asla loga yazılmaz.
                print(f"   ⚠️ Telegram bağlantı hatası ({attempt}/{attempts}): "
                      f"{str(e).replace(TELEGRAM_BOT_TOKEN, '***') if TELEGRAM_BOT_TOKEN else type(e).__name__}")
                time.sleep(3 * attempt)
        return False

    def send_text(self, text: str) -> bool:
        if self.dry_run:
            print("   [DRY-RUN] " + text.replace("\n", "\n             "))
            return True
        return self._post("sendMessage", {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML",
                                          "disable_web_page_preview": "true"})

    @staticmethod
    def build_caption(job: dict, result: dict, rank: int | None = None) -> str:
        esc = lambda v, d="": html.escape(str(v or d))
        matched = ", ".join(result.get("matched_skills", [])[:8]) or "-"
        missing = ", ".join(result.get("missing_skills", [])[:6]) or "-"
        head = f"#{rank} " if rank else ""
        note = "\n⚠️ <i>Sadece arama kartı okunabildi; ilanı kontrol et.</i>" if job.get("card_only") else ""
        posted = f" · 🗓 {esc(job.get('date_posted'))}" if job.get("date_posted") else ""
        score = result.get("match_score", 0)
        band = "🟢 Strong Fit" if score >= 85 else ("🟡 Good Fit" if score >= 75 else "🟠 Moderate Fit")
        cap = (f"{head}📌 <b>{esc(job.get('title'), 'Role')}</b>\n"
               f"🏢 {esc(job.get('company'), 'Unknown')} · 📍 {esc(_place(job))}{posted}\n"
               f"📊 <b>%{score}</b> {band} — {esc(result.get('reason'))}\n"
               f"✅ {esc(matched)}\n❌ Eksik: {esc(missing)}{note}\n"
               f"🌐 {esc(job.get('site', '').capitalize())}\n🔗 {esc(job.get('url'))}")
        if len(cap) > CAPTION_LIMIT:  # önce eksik/eşleşen listeleri kısalt, link asla kesilmesin
            # Güvenlik: önce ham metni kısalt, SONRA kaçışla (kaçışlı HTML'i kesmek "&am" gibi bozuk etiket bırakır).
            url = str(job.get("url") or "")
            url = url if len(url) <= 700 else url[:700]
            cap = (f"{head}📌 <b>{esc(str(job.get('title') or 'Role')[:120])}</b>\n"
                   f"🏢 {esc(str(job.get('company') or '')[:60])}\n"
                   f"📊 <b>%{result.get('match_score', 0)}</b>\n🔗 {esc(url)}")
        return cap

    def send_job(self, job: dict, result: dict, letter_path: str | None = None, rank: int | None = None,
                 cv_path: str | None = None) -> bool:
        """İlanı, cover letter ve ilana özel CV ile birlikte tek mesajda (belge albümü) gönderir."""
        caption = self.build_caption(job, result, rank)
        docs = [p for p in (letter_path, cv_path) if p and os.path.exists(p)]
        if self.dry_run:
            names = ", ".join(os.path.basename(p) for p in docs) or "(ek yok)"
            print(f"   [DRY-RUN] 📎 {names}\n" + "\n".join("      " + l for l in caption.splitlines()))
            return True
        if not docs:
            return self.send_text(caption)
        if len(docs) == 1:
            return self._send_document(docs[0], caption)
        handles = [open(p, "rb") for p in docs]
        try:
            media = [{"type": "document", "media": f"attach://file{i}"} for i in range(len(docs))]
            media[-1].update({"caption": caption, "parse_mode": "HTML"})  # açıklama albümün altında görünür
            files = {f"file{i}": (os.path.basename(p), fh, "application/pdf")
                     for i, (p, fh) in enumerate(zip(docs, handles))}
            if self._post("sendMediaGroup", {"chat_id": TELEGRAM_CHAT_ID, "media": json.dumps(media)}, files=files):
                return True
        finally:
            for fh in handles:
                fh.close()
        # Albüm gönderilemezse belgeleri tek tek gönder (açıklama ilkinde).
        print("   ⚠️ Albüm gönderilemedi; belgeler tek tek gönderiliyor.")
        ok = self._send_document(docs[0], caption)
        return all([ok] + [self._send_document(p, "") for p in docs[1:]])

    def _send_document(self, path: str, caption: str) -> bool:
        data = {"chat_id": TELEGRAM_CHAT_ID}
        if caption:
            data.update({"caption": caption, "parse_mode": "HTML"})
        with open(path, "rb") as fh:
            return self._post("sendDocument", data, files={"document": (os.path.basename(path), fh, "application/pdf")})
