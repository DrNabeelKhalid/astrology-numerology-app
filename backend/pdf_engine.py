"""
PDF report in the same visual style as the website: dark pages, violet and gold accents, rounded cards.
"""
import functools
import importlib.util
import io
import math
import os
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)

# The light theme is a second copy of this module loaded with LIGHT preset (see _light_engine).
LIGHT = globals().get("LIGHT", False)


def _shade(dark, light):
    return colors.HexColor(light if LIGHT else dark)


BG, CARD, LINE = _shade("#0b0d12", "#ffffff"), _shade("#161a24", "#f5f5fa"), _shade("#2a2f3d", "#d9dbe6")
TEXT, MUTED = _shade("#eef0f6", "#191c27"), _shade("#9aa1b2", "#545b6e")
VIOLET, DEEP = _shade("#9d8ff8", "#5b4bc9"), _shade("#6d5ce7", "#6d5ce7")
GOLD, GREEN = _shade("#e0b978", "#8a6414"), _shade("#6cc7a1", "#1d7a55")
CORAL, BLUE = _shade("#f08a6c", "#b94a2c"), _shade("#6fa8f5", "#2866b8")
ELEMENT = {"Fire": CORAL, "Earth": GREEN, "Air": GOLD, "Water": BLUE}
MODE = {"Cardinal": VIOLET, "Fixed": _shade("#d58fd0", "#94428e"), "Mutable": _shade("#6fc3d6", "#1c7487")}
SIGN_GLYPHS = dict(zip("Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split(),
                       "♈♉♊♋♌♍♎♏♐♑♒♓"))
W, H = A4
MARGIN = 36
WIDTH = W - 2 * MARGIN


def _register_fonts():
    """Use Segoe UI where available (Windows); otherwise the built-in PDF fonts without astrology glyphs."""
    folder = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
    try:
        for name, file in (("UI", "segoeui.ttf"), ("UIB", "segoeuib.ttf"), ("SYM", "seguisym.ttf")):
            pdfmetrics.registerFont(TTFont(name, os.path.join(folder, file)))
        pdfmetrics.registerFontFamily("UI", normal="UI", bold="UIB", italic="UI", boldItalic="UIB")
        return "UI", "UIB", "SYM"
    except Exception:
        return "Helvetica", "Helvetica-Bold", None


FONT, BOLD, SYM = _register_fonts()


def style(name, size=9, color=TEXT, font=None, lead=None, align=0, **kw):
    return ParagraphStyle(name, fontName=font or FONT, fontSize=size, leading=lead or size * 1.4,
                          textColor=color, alignment=align, **kw)


BODY = style("body", 9)
SMALL = style("small", 8, MUTED)
KICKER = style("kicker", 7.5, VIOLET, BOLD)
H2 = style("h2", 18, TEXT, BOLD, spaceAfter=10)
H3 = style("h3", 11.5, TEXT, BOLD, spaceBefore=10, spaceAfter=6)
CARD_TITLE = style("ct", 10, TEXT, BOLD, 18)
BIG = style("big", 19, TEXT, BOLD, 23)


def clean(value):
    """Removes emoji (not in the PDF fonts) and escapes markup."""
    text = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u2B00-\u2BFF\u26AA]", "", str(value))
    return escape(text.strip())


def P(text, s=BODY):
    return Paragraph(text, s)


def sym(glyph, color=VIOLET, size=11):
    if not SYM or not glyph or glyph in ("ASC", "MC"):
        return ""
    return f'<font name="{SYM}" size="{size}" color="#{color.hexval()[2:]}">{glyph}</font>'


def tint(color, text):
    return f'<font color="#{color.hexval()[2:]}">{text}</font>'


def card(content, width, accent=None, fill=CARD):
    t = Table([[content]], colWidths=[width])
    cmds = [("BACKGROUND", (0, 0), (-1, -1), fill), ("ROUNDEDCORNERS", [8, 8, 8, 8]),
            ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]
    if accent:
        cmds.append(("LINEABOVE", (0, 0), (-1, 0), 2, accent))
    t.setStyle(TableStyle(cmds))
    return t


def grid(items, columns, gap=8):
    """Equal-height cards in rows. Each row is its own table, so pages break cleanly between rows."""
    width = (WIDTH - gap * (columns - 1)) / columns
    widths = []
    for i in range(columns):
        widths += ([gap] if i else []) + [width]
    rows = []
    for start in range(0, len(items), columns):
        chunk = items[start:start + columns]
        row, cmds = [], [("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 8),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                         ("RIGHTPADDING", (0, 0), (-1, -1), 9)]
        for i in range(columns):
            if i:
                row.append("")
            content, accent = chunk[i] if i < len(chunk) else (None, None)
            row.append(content or "")
            if content:
                c = i * 2
                cmds += [("BACKGROUND", (c, 0), (c, 0), CARD), ("BOX", (c, 0), (c, 0), 0.6, LINE)]
                if accent:
                    cmds.append(("LINEABOVE", (c, 0), (c, 0), 2, accent))
        t = Table([row], colWidths=widths)
        t.setStyle(TableStyle(cmds))
        rows.append([t])
    outer = Table(rows, colWidths=[WIDTH])
    outer.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), gap)]))
    return outer


def section(kicker, title, space=260):
    return [CondPageBreak(space), Spacer(1, 16), P(kicker.upper(), KICKER), P(title, H2)]


class Bar(Flowable):
    def __init__(self, parts, height=6):
        super().__init__()
        self.parts, self.height = parts, height

    def wrap(self, w, h):
        self.width = w
        return w, self.height + 4

    def draw(self):
        c, r = self.canv, self.height / 2
        c.setFillColor(LINE)
        c.roundRect(0, 2, self.width, self.height, r, stroke=0, fill=1)
        clip = c.beginPath()
        clip.roundRect(0, 2, self.width, self.height, r)
        c.saveState()
        c.clipPath(clip, stroke=0)
        x = 0
        for fraction, color in self.parts:
            c.setFillColor(color)
            c.rect(x, 2, self.width * fraction, self.height, stroke=0, fill=1)
            x += self.width * fraction
        c.restoreState()


def score(label, value):
    value = int(value)
    return [P(label, SMALL), P(f"{value}%", BIG), Bar([(value / 100, GREEN if value >= 85 else VIOLET if value >= 75 else GOLD)])]


class Wheel(Flowable):
    """Natal wheel with sign ring, house lines, aspect lines and planets."""

    def __init__(self, chart, size=300):
        super().__init__()
        self.chart, self.size = chart, size

    def wrap(self, w, h):
        self.width = w
        return w, self.size

    def draw(self):
        c, R = self.canv, self.size / 2
        cx, cy = self.width / 2, R
        planets = self.chart.get("planets", {})
        asc = planets.get("Ascendant", {}).get("longitude", 0)

        def point(lon, radius):
            a = math.radians(180 + lon - asc)
            return cx + radius * math.cos(a), cy + radius * math.sin(a)

        c.setStrokeColor(DEEP)
        c.setFillColor(CARD)
        c.circle(cx, cy, R - 2, stroke=1, fill=1)
        c.setStrokeColor(LINE)
        c.circle(cx, cy, R * 0.82, stroke=1, fill=0)
        c.setFillColor(BG)
        c.circle(cx, cy, R * 0.52, stroke=1, fill=1)
        for i, (name, glyph) in enumerate(SIGN_GLYPHS.items()):
            c.setStrokeColor(LINE)
            c.line(*point(i * 30, R * 0.52), *point(i * 30, R - 2))
            x, y = point(i * 30 + 15, R * 0.905)
            c.setFillColor(list(ELEMENT.values())[i % 4])
            c.setFont(SYM or BOLD, 11 if SYM else 7)
            c.drawCentredString(x, y - 4, glyph if SYM else name[:3])
        for a in self.chart.get("aspects", []):
            one, two = planets.get(a["body1"]), planets.get(a["body2"])
            if one and two:
                c.setStrokeColor(CORAL if "Challenging" in a["nature"] else VIOLET)
                c.setLineWidth(0.5)
                c.line(*point(one["longitude"], R * 0.52), *point(two["longitude"], R * 0.52))
        c.setLineWidth(1)
        placed = []
        for p in sorted(planets.values(), key=lambda p: p["longitude"]):
            radius = R * 0.72
            while any(math.dist(point(p["longitude"], radius), q) < 17 for q in placed):
                radius -= 16
            x, y = point(p["longitude"], radius)
            placed.append((x, y))
            c.setFillColor(BG)
            c.setStrokeColor(VIOLET)
            c.circle(x, y, 8, stroke=1, fill=1)
            c.setFillColor(TEXT)
            short = p["symbol"] in ("ASC", "MC")
            c.setFont(BOLD if short or not SYM else SYM, 5.5 if short or not SYM else 9)
            c.drawCentredString(x, y - (2 if short else 3), p["symbol"] if SYM or short else p["name"][:2])


def _page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(BG)
    canvas.rect(0, 0, W, H, stroke=0, fill=1)
    canvas.setFillColor(DEEP)
    canvas.roundRect(MARGIN, H - 34, 14, 14, 4, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont(BOLD, 8.5)
    canvas.drawCentredString(MARGIN + 7, H - 30, "A")
    canvas.setFillColor(TEXT)
    canvas.drawString(MARGIN + 20, H - 30, "AstraNumerics")
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, 7.5)
    canvas.drawRightString(W - MARGIN, H - 30, doc.client_name)
    canvas.drawString(MARGIN, 20, "For reflection and educational use, not professional advice.")
    canvas.drawRightString(W - MARGIN, 20, f"Page {doc.page}")
    canvas.restoreState()


def _cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(BG)
    canvas.rect(0, 0, W, H, stroke=0, fill=1)
    canvas.setStrokeColor(_shade("#2b2752", "#cfcaf3"))
    cx, cy = W / 2, H - 250
    for r in (190, 150, 95):
        canvas.circle(cx, cy, r, stroke=1, fill=0)
    canvas.setStrokeColor(_shade("#5a4d35", "#d8c291"))
    for start in (90, 270):
        pts = [(cx + 95 * math.cos(math.radians(start + k * 120)), cy + 95 * math.sin(math.radians(start + k * 120))) for k in range(3)]
        for i in range(3):
            canvas.line(*pts[i], *pts[(i + 1) % 3])
    canvas.setFillColor(_shade("#2a2456", "#e6e3fb"))
    canvas.circle(cx, cy, 42, stroke=0, fill=1)
    if SYM:
        canvas.setFillColor(VIOLET)
        canvas.setFont(SYM, 18)
        for i, glyph in enumerate(SIGN_GLYPHS.values()):
            a = math.radians(i * 30 + 15)
            canvas.drawCentredString(cx + 170 * math.cos(a), cy + 170 * math.sin(a) - 6, glyph)
    canvas.restoreState()


@functools.lru_cache(maxsize=None)
def _light_engine():
    spec = importlib.util.spec_from_file_location("pdf_engine_light", __file__)
    module = importlib.util.module_from_spec(spec)
    module.LIGHT = True
    spec.loader.exec_module(module)
    return module


def generate_pdf_report(data: dict, light: bool = False) -> bytes:
    if light and not LIGHT:
        return _light_engine().generate_pdf_report(data)
    astrology = data.get("astrology", {})
    numerology = data.get("numerology", {})
    career = data.get("career", {})
    horoscope = data.get("horoscope", {})
    synastry = data.get("synastry")
    name = clean(data.get("full_name", "Client"))
    dob = clean(data.get("birth_date", data.get("date_of_birth", "")))
    planets = astrology.get("planets", {})

    buffer = io.BytesIO()
    doc = BaseDocTemplate(buffer, pagesize=A4, title=f"AstraNumerics report - {data.get('full_name', '')}")
    doc.client_name = str(data.get("full_name", ""))
    frame = Frame(MARGIN, 34, WIDTH, H - 80, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    cover_frame = Frame(MARGIN, 36, WIDTH, H - 72, leftPadding=0, rightPadding=0)
    doc.addPageTemplates([PageTemplate("cover", [cover_frame], onPage=_cover),
                          PageTemplate("page", [frame], onPage=_page)])

    # Cover
    centre = lambda n, size, color, font=FONT: style(n, size, color, font, align=1)
    big_three = []
    for label, key in (("SUN SIGN", "sun_sign"), ("MOON SIGN", "moon_sign"), ("RISING SIGN", "rising_sign")):
        sign = astrology.get(key, "")
        big_three.append(([P(label, centre("l" + key, 7.5, MUTED, BOLD)), P(sym(SIGN_GLYPHS.get(sign), VIOLET, 24), centre("g" + key, 24, VIOLET)),
                           Spacer(1, 6), P(clean(sign), centre("s" + key, 15, TEXT, BOLD))], VIOLET))
    story = [NextPageTemplate("page"), Spacer(1, 425),
             P("PERSONAL REPORT", centre("k", 9, VIOLET, BOLD)), Spacer(1, 6),
             P(name, centre("n", 30, TEXT, BOLD)), Spacer(1, 4),
             P(f"Born {dob} at {clean(data.get('birth_time', ''))}", centre("d", 10.5, MUTED)), Spacer(1, 30),
             grid(big_three, 3), PageBreak()]

    # Natal chart
    story += [P("NATAL CHART", KICKER), P("Your sky at birth", H2), Wheel(astrology), Spacer(1, 12)]
    balances = []
    for title, key, palette in (("Elements", "elements", ELEMENT), ("Modes", "modalities", MODE)):
        counts = astrology.get(key, {})
        total = sum(counts.values()) or 1
        legend = "&nbsp;&nbsp; ".join(f"{tint(palette[k], '●')} {k} {round(v / total * 100)}%" for k, v in counts.items())
        balances.append(([P(title, CARD_TITLE), Spacer(1, 4), Bar([(v / total, palette[k]) for k, v in counts.items()], 8), P(legend, SMALL)], None))
    story.append(grid(balances, 2))

    story += section("Placements", "Planets")
    story.append(grid([([P(f"{sym(p['symbol'], ELEMENT[p['element']], 13)} &nbsp;<b>{p['name']} in {p['sign']}</b>", CARD_TITLE),
                         P(f"{p['deg']}° {p['minutes']:02d}′ &nbsp;·&nbsp; House {p['house']}", SMALL),
                         P(clean(p["archetype"]).replace("The ", "", 1), SMALL)], ELEMENT[p["element"]]) for p in planets.values()], 3))

    story += section("Life areas", "The twelve houses")
    story.append(grid([([P(f"<b>House {h['house']}</b> &nbsp;{tint(ELEMENT[h['element']], h['sign'])}", CARD_TITLE),
                         P(clean(h["domain"]), SMALL),
                         P(tint(GOLD, clean(", ".join(h["residents"]))) if h["residents"] else "No planets", SMALL)], None)
                       for h in astrology.get("houses", [])], 3))

    story += section("Connections", "Strongest aspects")
    aspects = sorted(astrology.get("aspects", []), key=lambda a: a["orb"])[:10]
    story.append(grid([([P(f"<b>{a['body1']} {a['aspect'].lower()} {a['body2']}</b>", CARD_TITLE),
                         P(f"{tint(CORAL if 'Challenging' in a['nature'] else GREEN, clean(a['nature']))} &nbsp;·&nbsp; orb {a['orb']}°", SMALL),
                         P(clean(a.get("guidance", "")), SMALL)], CORAL if "Challenging" in a["nature"] else GREEN) for a in aspects], 2))

    # Numerology
    loshu = numerology.get("loshu_grid", {})
    stats = [("Life path", numerology.get("life_path", {}).get("number")),
             ("Chaldean", numerology.get("chaldean", {}).get("expression", {}).get("number")),
             ("Pythagorean", numerology.get("pythagorean", {}).get("expression", {}).get("number")),
             ("Driver", loshu.get("driver_number")), ("Conductor", loshu.get("conductor_number")), ("Kua", loshu.get("kua_number"))]
    story += section("Numerology", "Your core numbers", 400)
    story.append(grid([([P(k, style("sl", 7.5, MUTED, align=1)), P(str(v), style("sv", 20, VIOLET, BOLD, align=1))], None) for k, v in stats], 6, 6))

    if loshu.get("grid_layout"):
        cells = []
        for row in loshu["grid_layout"]:
            for c in row:
                present = c.get("count", 0) > 0
                cells.append(([P(f"{c.get('num')} · {c.get('element')}", SMALL),
                               P(str(c.get("str")) if present else "–", style("lv", 21, VIOLET if present else LINE, BOLD, align=1))],
                              VIOLET if present else None))
        story += [CondPageBreak(250), P("Lo Shu grid", H3), grid(cells, 3, 6)]

    if loshu.get("planes"):
        story += [CondPageBreak(180), P("Planes and yogas", H3), grid(
            [([P(f"{tint(GREEN if p.get('present') else MUTED, '●')} &nbsp;<b>{clean(n)}</b>", CARD_TITLE),
               P(("Active. " if p.get("present") else "Incomplete. ") + clean(p.get("desc", "")), SMALL)], None)
             for n, p in loshu["planes"].items()], 2)]

    if loshu.get("missing_numbers"):
        story += [CondPageBreak(150), P("Missing numbers and remedies", H3), grid(
            [([P(f"<b>Number {r.get('number')}</b> · {clean(r.get('element', ''))}", CARD_TITLE),
               P(clean(r.get("remedy", "")), SMALL)], GOLD) for r in loshu["missing_numbers"]], 2)]

    analysis = numerology.get("name_spelling_analysis")
    if analysis:
        current = analysis["current"]
        meaning = current["meaning"]
        tone = lambda c: CORAL if c["bad"] else GREEN if c["ok"] else GOLD
        story += section("Name analysis", clean(analysis["current_name"]), 220)
        sums = " &nbsp;+&nbsp; ".join(f"{clean(w['word'])} {w['total']}" for w in current["words"])
        story.append(card([P(f"<b>{current['chaldean_compound']} · {clean(meaning['name'])}</b>", CARD_TITLE),
                           P(clean(meaning["vibe"]), BODY), P(f"{sums} = {current['chaldean_compound']}, reduces to {current['chaldean_expression']}", SMALL),
                           P(tint(GOLD, clean(analysis["current_harmony_status"])), SMALL)], WIDTH, VIOLET))
        story += [Spacer(1, 8), grid([([P(clean(c["label"]), SMALL), P(tint(tone(c), f"<b>{clean(c['detail'])}</b>"), CARD_TITLE)], tone(c))
                                      for c in current["checks"]], 3)]
        variations = analysis.get("recommended_variations", [])
        if variations:
            story += [CondPageBreak(150), P("Suggested spellings", H3), grid(
                [([P(f"<b>{clean(v['spelling'])}</b>", CARD_TITLE),
                   P(tint(GREEN if v["rating"] == "Excellent" else VIOLET, f"{v['rating']} · total {v['chaldean_compound']} ({clean(v['chaldean_name'])})"), SMALL),
                   P(clean(v["change"]), SMALL)], None) for v in variations], 2)]

    mobiles = (numerology.get("mobile_analysis") or {}).get("mobile_analysis_list", [])
    if mobiles:
        story += [CondPageBreak(150), P("Mobile numbers", H3), grid(
            [([P(f"<b>{clean(m.get('mobile_number', ''))}</b>", CARD_TITLE),
               P(f"Digit {m.get('total_single_digit')} · {clean(m.get('ruling_planet', ''))}", SMALL),
               P(f"{m.get('compatibility_score')} out of 100 · {clean(m.get('compatibility_label', ''))}", SMALL),
               Bar([(m.get("compatibility_score", 0) / 100, VIOLET)]),
               P("<br/>".join(f"{clean(c['label'])}: {clean(c['detail'])}" for c in m.get("checks", [])), SMALL)], None) for m in mobiles], 2)]

    # Career
    if career.get("overall_career_title"):
        story += section("Career", clean(career["overall_career_title"]), 300)
        story.append(card(score("Business ownership suitability", career.get("business_ownership_rating", 0))
                          + [P(clean(career.get("business_verdict", "")), BODY)], WIDTH, VIOLET))
        story += [P("Recommended sectors", H3), grid(
            [([P(f"<b>{clean(s.get('sector_name', ''))}</b>", CARD_TITLE),
               P(tint(GREEN, f"{s.get('match_percentage')}% match"), SMALL),
               P(clean(" · ".join(s.get("top_job_titles", []))), SMALL)], None) for s in career.get("top_recommended_sectors", [])], 3)]
        remedies = career.get("career_elevation_remedies", {})
        story += [Spacer(1, 8), grid([
            ([P("Work style", CARD_TITLE), P(clean(career.get("work_environment_style", "")), SMALL)], GREEN),
            ([P("Avoid", CARD_TITLE), P(clean(" ".join(career.get("sectors_to_avoid", []))), SMALL)], CORAL),
            ([P("Power days and colours", CARD_TITLE), P(clean(remedies.get("power_days", "")), SMALL), P(clean(remedies.get("career_colors", "")), SMALL)], GOLD)], 3)]

    # Life cycles
    cycles = (numerology.get("pinnacles") or {}).get("pinnacle_cycles", [])
    if cycles:
        story += section("Life cycles", "Four pinnacles and challenges", 250)
        story.append(grid([([P(clean(p.get("age_range", "")), KICKER), P(f"<b>{clean(p.get('pinnacle_phase', ''))}</b>", CARD_TITLE),
                             P(f"Peak {tint(VIOLET, p.get('number'))} &nbsp; Challenge {tint(GOLD, p.get('challenge_number'))}", style("pk", 13, TEXT, BOLD)),
                             P(f"<b>{clean(p.get('interpretation', {}).get('theme', ''))}.</b> {clean(p.get('interpretation', {}).get('desc', ''))}", SMALL)], VIOLET)
                           for p in cycles], 2))

    # Compatibility
    story += section("Compatibility", "Partnership match", 300 if synastry else 100)
    if synastry:
        people = []
        for who in (synastry.get("person1", {}), synastry.get("person2", {})):
            people.append(([P(f"<b>{clean(who.get('name', ''))}</b>", CARD_TITLE),
                            P(f"Sun {who.get('sun_sign', '')} · Moon {who.get('moon_sign', '')} · Life path {who.get('life_path', '')}", SMALL)], None))
        story += [grid(people, 2), Spacer(1, 8)]
        rel = synastry.get("four_pillars", {})
        story += [P(f"Relationship {synastry.get('overall_compatibility_score')}% · {clean(synastry.get('synergy_title', ''))}", H3),
                  grid([(score(label, rel.get(key, 0)), None) for label, key in (
                      ("Romance", "romantic_score"), ("Passion", "passion_score"),
                      ("Communication", "communication_score"), ("Security", "security_score"))], 4)]
        biz = synastry.get("business_partnership", {})
        if biz:
            pillars = biz.get("pillars", {})
            story += [CondPageBreak(160), P(f"Business {biz.get('business_score')}% · {clean(biz.get('business_archetype', ''))}", H3),
                      grid([(score(label, pillars.get(key, 0)), None) for label, key in (
                          ("Finance", "financial_management"), ("Leadership", "executive_leadership"),
                          ("Strategy", "innovation_strategy"), ("Trust", "trust_security"))], 4),
                      Spacer(1, 8),
                      card([P("<b>Industries:</b> " + clean(", ".join(biz.get("recommended_industries", [])))),
                            P("<b>Watch out:</b> " + clean(biz.get("financial_pitfall_warning", ""))),
                            P("<b>Strategy:</b> " + clean(biz.get("business_advice", "")))], WIDTH, GOLD)]
    else:
        story.append(card(P("No partner match yet. Run the Compatibility section on the website, then download the report again.", SMALL), WIDTH))

    # Forecast
    story += section("Forecast", "Today's guidance", 140)
    story.append(card([P(clean(horoscope.get("cosmic_vibe", "")), style("vibe", 12, TEXT, BOLD)), Spacer(1, 4),
                       P(f"Lucky numbers {tint(GOLD, ', '.join(map(str, horoscope.get('lucky_numbers', []))))} &nbsp;·&nbsp; "
                         f"Power colour {tint(GOLD, clean(horoscope.get('power_color', '')))}", SMALL)], WIDTH, VIOLET))

    timing = data.get("insights")
    if timing:
        now = timing["personal"]
        story += section("Timing", "The year ahead", 330)
        story.append(card([P(f"Personal year {now['year']} · {now['theme']}", CARD_TITLE), P(now["advice"], BODY)], WIDTH, VIOLET))
        story += [P("Next 12 months", H3), grid(
            [([P(m["label"], style("ml", 7.5, MUTED, align=1)), P(str(m["number"]), style("mn", 16, VIOLET, BOLD, align=1)),
               P(m["theme"], style("mt", 7, MUTED, align=1))], None) for m in timing["months"]], 6, 6)]
        if timing["transits"]:
            story += [CondPageBreak(160), P("Current transits to your chart", H3), grid(
                [([P(f"<b>{t['transit']} {t['aspect']} your {t['natal']}</b>", CARD_TITLE),
                   P(f"orb {t['orb']}° · {'building' if t['applying'] else 'fading'}", SMALL)],
                  CORAL if t["aspect"] in ("square", "opposite") else GREEN) for t in timing["transits"][:8]], 2)]
        sr = timing["solar_return"]
        story += [Spacer(1, 8), card([P("Solar return", CARD_TITLE),
                  P(f"{sr['date']}, {sr['time']} · Rising {sr['rising']['sign']} · Moon {sr['moon']['sign']}", SMALL),
                  P(f"Calculated {timing['as_of']}", SMALL)], WIDTH, GOLD)]

    doc.build(story)
    return buffer.getvalue()
