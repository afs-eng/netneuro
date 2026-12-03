from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

BRASILIA = ZoneInfo("America/Sao_Paulo")


def today_in_brasilia():
    return timezone.now().astimezone(BRASILIA).date()


def merged_windows(windows):
    merged = []
    for window in sorted(windows, key=lambda value: value["start"]):
        if merged and merged[-1]["end"] == window["start"]:
            merged[-1]["end"] = window["end"]
        else:
            merged.append({"start": window["start"], "end": window["end"]})
    return merged


def public_availability(schedule, preferences, start, end):
    now = timezone.now()
    weekly = schedule.weekly if schedule else []
    exceptions = {item["date"]: item["windows"] for item in schedule.exceptions} if schedule else {}
    days = []
    day = start
    while day <= end:
        slots = []
        windows = exceptions.get(day.isoformat(), [
            item for item in weekly if item["weekday"] == day.weekday()
        ])
        if preferences:
            duration = timedelta(minutes=preferences.session_duration_minutes)
            block = duration + timedelta(minutes=preferences.break_minutes)
            for window in merged_windows(windows):
                cursor = datetime.combine(day, time.fromisoformat(window["start"]), BRASILIA)
                limit = datetime.combine(day, time.fromisoformat(window["end"]), BRASILIA)
                # A faixa informada comporta o atendimento E o intervalo final.
                while cursor + block <= limit:
                    if cursor > now:
                        slots.append({
                            "starts_at": cursor.isoformat(),
                            "ends_at": (cursor + duration).isoformat(),
                        })
                    cursor += block
        days.append({"date": day.isoformat(), "slots": slots})
        day += timedelta(days=1)
    return {"timezone": str(BRASILIA), "start": start.isoformat(), "end": end.isoformat(),
            "days": days}
