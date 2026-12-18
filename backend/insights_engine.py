"""
Timing insights: transits, moon phase, solar return, secondary progressions and
personal year/month/day numbers. Uses the Swiss Ephemeris (Moshier mode, no data files).
"""
import math
from datetime import datetime, timezone
from typing import Any, Dict

import swisseph as swe

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
         "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS,
          "Mars": swe.MARS, "Jupiter": swe.JUPITER, "Saturn": swe.SATURN,
          "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE, "Pluto": swe.PLUTO}
FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED
ASPECTS = [("conjunct", 0), ("sextile", 60), ("square", 90), ("trine", 120), ("opposite", 180)]
PHASES = ["New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
          "Full Moon", "Waning Gibbous", "Last Quarter", "Waning Crescent"]
YEAR_THEMES = {
    1: ("New beginnings", "Start things, set direction and act independently."),
    2: ("Partnership", "Be patient, cooperate and let plans mature."),
    3: ("Expression", "Communicate, create and widen your social circle."),
    4: ("Foundations", "Organise, work steadily and build structure."),
    5: ("Change", "Expect movement; stay flexible and try new things."),
    6: ("Responsibility", "Home, family and commitments come first."),
    7: ("Reflection", "Study, rest and look inward before the next push."),
    8: ("Achievement", "Focus on career, money and leadership."),
    9: ("Completion", "Finish, release and make room for what is next."),
}


def _jd(dt: datetime) -> float:
    return swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60)


def _calc(jd: float, body: int):
    values = swe.calc_ut(jd, body, FLAGS)[0]
    return values[0], values[3]  # longitude, daily speed


def _place(lon: float) -> Dict[str, Any]:
    lon %= 360
    return {"sign": SIGNS[int(lon // 30)], "degree": int(lon % 30), "minute": int(lon % 1 * 60)}


def _gap(a: float, b: float) -> float:
    """Signed shortest distance a - b in degrees."""
    return (a - b + 180) % 360 - 180


def _moon_phase(jd: float) -> Dict[str, Any]:
    sun, _ = _calc(jd, swe.SUN)
    moon, _ = _calc(jd, swe.MOON)
    angle = (moon - sun) % 360
    lit = (1 - math.cos(math.radians(angle))) / 2
    return {"name": PHASES[int((angle + 22.5) // 45) % 8], "illumination": round(lit * 100),
            "moon": _place(moon)}


def _reduce(n: int) -> int:
    while n > 9:
        n = sum(int(c) for c in str(n))
    return n


def _solar_return(natal_sun: float, year: int, month: int, day: int) -> float:
    jd = swe.julday(year, month, min(day, 28), 12)
    for _ in range(8):
        lon, speed = _calc(jd, swe.SUN)
        jd -= _gap(lon, natal_sun) / speed
    return jd


def calculate_insights(year: int, month: int, day: int, hour: float, minute: float,
                       latitude: float, longitude: float, now: datetime = None) -> Dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    birth = datetime(year, month, day, int(hour), int(minute), tzinfo=timezone.utc)
    if birth > now:
        raise ValueError("Birth date is in the future")
    jd_birth, jd_now = _jd(birth), _jd(now)
    natal = {name: _calc(jd_birth, body)[0] for name, body in BODIES.items()}
    natal["Ascendant"] = swe.houses(jd_birth, latitude, longitude, b"W")[1][0]

    sky, transits = [], []
    for name, body in BODIES.items():
        lon, speed = _calc(jd_now, body)
        sky.append({"name": name, "retrograde": speed < 0, **_place(lon)})
        if name == "Moon":  # moves too fast to be meaningful for a day-level list
            continue
        for target, natal_lon in natal.items():
            sep = abs(_gap(lon, natal_lon))
            for aspect, angle in ASPECTS:
                orb = abs(sep - angle)
                if orb <= 3:
                    later = abs(abs(_gap(lon + speed * 0.1, natal_lon)) - angle)
                    transits.append({"transit": name, "aspect": aspect, "natal": target,
                                     "orb": round(orb, 2), "applying": later < orb})
    transits.sort(key=lambda t: t["orb"])

    # Most recent solar return
    jd_return = _solar_return(natal["Sun"], now.year, month, day)
    return_year = now.year
    if jd_return > jd_now:
        return_year -= 1
        jd_return = _solar_return(natal["Sun"], return_year, month, day)
    y, m, d, h = swe.revjul(jd_return)
    solar_return = {
        "date": f"{y:04d}-{m:02d}-{d:02d}",
        "time": f"{int(h):02d}:{int(h % 1 * 60):02d} UTC",
        "rising": _place(swe.houses(jd_return, latitude, longitude, b"W")[1][0]),
        "moon": _place(_calc(jd_return, swe.MOON)[0]),
    }

    # Secondary progressions: one day after birth equals one year of life
    jd_prog = jd_birth + (jd_now - jd_birth) / 365.2422
    progressed = {name: _place(_calc(jd_prog, BODIES[name])[0])
                  for name in ("Sun", "Moon", "Mercury", "Venus", "Mars")}

    def personal(y_: int, m_: int) -> Dict[str, int]:
        py = _reduce(_reduce(month) + _reduce(day) + _reduce(y_))
        return {"year": py, "month": _reduce(py + m_)}

    current = personal(now.year, now.month)
    months = []
    for i in range(12):
        y_, m_ = now.year + (now.month - 1 + i) // 12, (now.month - 1 + i) % 12 + 1
        num = personal(y_, m_)["month"]
        months.append({"label": datetime(y_, m_, 1).strftime("%b %Y"), "number": num,
                       "theme": YEAR_THEMES[num][0]})

    return {
        "as_of": now.strftime("%d %b %Y, %H:%M UTC"),
        "moon_today": _moon_phase(jd_now),
        "moon_birth": _moon_phase(jd_birth),
        "personal": {**current, "day": _reduce(current["month"] + _reduce(now.day)),
                     "theme": YEAR_THEMES[current["year"]][0], "advice": YEAR_THEMES[current["year"]][1]},
        "months": months,
        "transits": transits[:14],
        "sky": sky,
        "solar_return": solar_return,
        "progressed": progressed,
    }
