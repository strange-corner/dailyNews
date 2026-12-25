"""Sonne und Mond am Gübsensee für das Ausgabedatum."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import ephem


ZURICH = ZoneInfo("Europe/Zurich")


def astro_tex(day: date) -> str:
    """Drei Zeilen mit Schweizer Ortszeiten und Mondbeleuchtung am Mittag."""
    observer = ephem.Observer()
    observer.lat = "47:23:57"
    observer.lon = "9:18:48"
    # Standardrefraktion am freien Horizont, PyEphem berücksichtigt den Sonnenradius.
    observer.pressure = 0
    observer.horizon = "-0:34"
    midnight = datetime.combine(day, time.min, ZURICH)
    observer.date = midnight.astimezone(timezone.utc)
    sun = ephem.Sun()
    sunrise = observer.next_rising(sun).datetime()
    sunset = observer.next_setting(sun).datetime()
    hours, minutes = divmod(round((sunset - sunrise).total_seconds() / 60), 60)
    noon = datetime.combine(day, time(12), ZURICH)
    illumination = ephem.Moon(noon.astimezone(timezone.utc)).phase

    def local_time(utc: datetime) -> str:
        rounded = utc.replace(tzinfo=timezone.utc) + timedelta(seconds=30)
        return rounded.astimezone(ZURICH).strftime("%H:%M")

    return (
        "\\section{Sonne und Mond}\n"
        "\\noindent\\begin{tabular}{@{}l@{}}\n"
        f"☀ ↑ {local_time(sunrise)}, ↓ {local_time(sunset)} Uhr\\\\\n"
        f"Tageslänge {hours} Std. {minutes:02d} min\\\\\n"
        f"Mondphase {illumination:.0f}\\,\\% beleuchtet\n"
        "\\end{tabular}\\par\n"
    )
