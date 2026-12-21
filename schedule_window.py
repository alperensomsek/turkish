"""Sabah teslimi için zaman penceresi (21.12.2026).

GitHub'ın zamanlayıcısı çalışmaları saatlerce geciktirebiliyor (05:17 UTC'lik iş 10:46-12:59'da başladı).
Bu modül üç şeyi çözer:
  * budget(): tarama süresini, ilanlar sabah SEND_BY saatine kadar gönderilecek şekilde kısaltır.
  * quiet_now(): gece saatlerinde Telegram mesajları sessiz (bildirim sesi yok) gider.
  * slot_key(): workflow'daki "bu pencerede zaten çalıştı mı" kontrolü için pencere anahtarı.

Ayarlar (ortam değişkeni):
  BOT_TZ=Europe/Warsaw   SEND_BY=08:45   DAY_END_HOUR=15   LATE_BUDGET_MIN=90   MIN_BUDGET_MIN=30
  QUIET_HOURS=23-7       SLOT_START_HOUR=15   SLOTS_PER_DAY=1   BOT_UTC_OFFSET=1 (tz veritabanı yoksa)
Komut satırı:  python schedule_window.py slot   → pencere anahtarını yazar
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone


def _tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(os.getenv("BOT_TZ", "Europe/Warsaw"))
    except Exception:  # Windows'ta tzdata yoksa sabit fark
        return timezone(timedelta(hours=float(os.getenv("BOT_UTC_OFFSET", "1"))))


def now_local(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now.astimezone(_tz())


def _hm(value: str) -> tuple[int, int]:
    h, _, m = value.partition(":")
    return int(h), int(m or 0)


def budget(requested: float, now: datetime | None = None) -> float:
    """İstenen tarama süresini sabah teslim saatine göre kısaltır (dakika)."""
    local = now_local(now)
    sh, sm = _hm(os.getenv("SEND_BY", "08:45"))
    day_end = int(os.getenv("DAY_END_HOUR", "15"))
    late = float(os.getenv("LATE_BUDGET_MIN", "90"))
    floor = float(os.getenv("MIN_BUDGET_MIN", "30"))
    send_by = local.replace(hour=sh, minute=sm, second=0, microsecond=0)
    if local >= send_by:
        if local.hour < day_end:  # sabah kaçırıldı: uzun tarama yapma, bulduğunu çabuk gönder
            return max(min(requested, late), min(requested, floor))
        send_by += timedelta(days=1)  # akşam/gece çalışması: ertesi sabaha kadar zaman var
    minutes = (send_by - local).total_seconds() / 60 - 10  # gönderim için ~10 dk pay
    return max(min(requested, minutes), min(requested, floor))


def quiet_now(now: datetime | None = None) -> bool:
    start, _, end = os.getenv("QUIET_HOURS", "23-7").partition("-")
    s, e, h = int(start), int(end), now_local(now).hour
    return (h >= s or h < e) if s > e else (s <= h < e)


def slot_key(now: datetime | None = None) -> str:
    start = int(os.getenv("SLOT_START_HOUR", "15"))
    per_day = max(1, int(os.getenv("SLOTS_PER_DAY", "1")))
    shifted = now_local(now) - timedelta(hours=start)
    idx = shifted.hour // (24 // per_day)
    return f"{shifted.date().isoformat()}-{idx}"


if __name__ == "__main__":
    if sys.argv[1:] == ["slot"]:
        print(slot_key())
    else:
        local = now_local()
        print(f"yerel {local:%Y-%m-%d %H:%M} | pencere {slot_key()} | 240 dk istenirse → {budget(240):.0f} dk | "
              f"sessiz={quiet_now()}")
