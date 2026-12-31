"""Sonne und Mond am Gübsensee für das Ausgabedatum."""
import logging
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
    moon = ephem.Moon()
    moonrise = observer.next_rising(moon).datetime()
    moonset = observer.next_setting(moon).datetime()
    total_seconds = round((sunset - sunrise).total_seconds())
    total_minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(total_minutes, 60)

    next_full_moon = ephem.next_full_moon(midnight)
    next_new_moon = ephem.next_new_moon(midnight)
    if next_new_moon < next_full_moon:
        next_moon_str = "Neumond"
        next_moon = next_new_moon
    else:
        next_moon_str = "Vollmond"
        next_moon = next_full_moon
    moontime = next_moon.datetime().replace(tzinfo=timezone.utc).astimezone(ZoneInfo("Europe/Zurich"))
    nextmoonstr = moontime.strftime(f"{next_moon_str}: %a. %d.%m. %H:%M:%S Uhr")

    noon = datetime.combine(day, time(12), ZURICH)
    stichzeit = noon.astimezone(timezone.utc)
    ephem_moon = ephem.Moon(stichzeit)
    illumination = ephem_moon.phase
    phase = (
        "zunehmend"
        if ephem.next_full_moon(stichzeit) < ephem.next_new_moon(stichzeit)
        else "abnehmend"
    )


    def local_time(utc: datetime, *, check_day: bool = False) -> str:
        local = utc.replace(tzinfo=timezone.utc).astimezone(ZURICH)
        if check_day and local.date() != midnight.date():
            logging.info("Zeitpunkt %s ausserhalb des Ausgabedatums %s.", local, day)
            return r"{--}"
        return local.strftime("%H:%M:%S")


    return (
        "\\section{Sonne und Mond}\n"
        "{\\small\n"
        "\\noindent\\begin{tabular}{@{}l@{}}\n"
        f"Sonne: ↑ {local_time(sunrise)}, ↓ {local_time(sunset)} Uhr\\\\\n"
        f"Tageslänge: {hours} Std. {minutes:02d} Min. {seconds:02d} Sek.\\\\\n"
        f"Mond: ↑  {local_time(moonrise, check_day=True)}, ↓ {local_time(moonset, check_day=True)} Uhr\\\\\n"
        f"Mondphase (12 Uhr): {illumination:.0f}\\,\\% {phase}\\\\\n"
        f"{nextmoonstr}"
        "\\end{tabular}\\par\n"
        "}\n"  # small
    )
