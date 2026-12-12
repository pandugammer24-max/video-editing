"""Casual Finance (@CasuallyFinance) style 2D Stickman SVG Engine on pure white canvas.
Includes bold ink outlines, spiky-hair narrator stickman & gray-hair purple-tie official,
expressive eyes/mouths, brown pointer stick, $ money bags, maroon book, motorcycle,
bank building, and chained % debt weight metaphors.
"""

from __future__ import annotations

INK = "#111111"
SKIN = "#F5D2B0"
HAIR_DARK = "#1A1A1A"
HAIR_GRAY = "#9CA3AF"
CASH_GREEN = "#22C55E"
CASH_DARK = "#15803D"
BAG_GREEN = "#4ADE80"
BOOK_MAROON = "#7F1D1D"
STICK_BROWN = "#92400E"
ORANGE_DEBT = "#F97316"
TIE_PURPLE = "#7E22CE"


def draw_stickman(
    cx: float = 180,
    cy: float = 180,
    scale: float = 1.0,
    pose: str = "pointer_right",
    expr: str = "neutral",
    variant: str = "narrator",
    uid: str = "sm",
) -> str:
    """Return an animated-ready SVG <g id='{uid}-char'> stickman."""
    hair_col = HAIR_GRAY if variant == "official" else HAIR_DARK
    hair_path = (
        f'<path d="M {cx-34} {cy-18} Q {cx-20} {cy-48} {cx+6} {cy-46} Q {cx+34} {cy-42} {cx+35} {cy-16} '
        f'Q {cx+12} {cy-30} {cx-10} {cy-26} Z" fill="{hair_col}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>'
        if variant == "official"
        else f'<path d="M {cx-30} {cy-22} L {cx-22} {cy-46} L {cx-8} {cy-34} L {cx+4} {cy-50} L {cx+16} {cy-34} L {cx+30} {cy-44} L {cx+28} {cy-20} Z" '
             f'fill="{hair_col}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>'
    )

    if expr == "smile_closed":
        eyes = (
            f'<path d="M {cx-16} {cy-4} Q {cx-10} {cy-11} {cx-4} {cy-4}" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>'
            f'<path d="M {cx+6} {cy-4} Q {cx+12} {cy-11} {cx+18} {cy-4}" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>'
        )
        mouth = f'<path d="M {cx-10} {cy+12} Q {cx} {cy+22} {cx+12} {cy+12}" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>'
    elif expr == "shocked":
        eyes = (
            f'<circle cx="{cx-10}" cy="{cy-4}" r="6" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="{cx+12}" cy="{cy-4}" r="6" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="{cx-10}" cy="{cy-4}" r="2.4" fill="{INK}"/>'
            f'<circle cx="{cx+12}" cy="{cy-4}" r="2.4" fill="{INK}"/>'
        )
        mouth = f'<ellipse cx="{cx+1}" cy="{cy+16}" rx="7" ry="9" fill="#1F2937" stroke="{INK}" stroke-width="3.2"/>'
    elif expr == "worried":
        eyes = (
            f'<circle cx="{cx-10}" cy="{cy-2}" r="3.8" fill="{INK}"/>'
            f'<circle cx="{cx+12}" cy="{cy-2}" r="3.8" fill="{INK}"/>'
            f'<path d="M {cx-18} {cy-12} L {cx-4} {cy-8}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M {cx+6} {cy-8} L {cx+20} {cy-12}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
        )
        mouth = f'<path d="M {cx-10} {cy+17} Q {cx} {cy+11} {cx+11} {cy+17}" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>'
    else:
        eyes = (
            f'<circle cx="{cx-10}" cy="{cy-2}" r="4" fill="{INK}"/>'
            f'<circle cx="{cx+12}" cy="{cy-2}" r="4" fill="{INK}"/>'
        )
        mouth = f'<path d="M {cx-9} {cy+14} L {cx+11} {cy+14}" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>'

    tie = (
        f'<polygon points="{cx},{cy+38} {cx-7},{cy+68} {cx},{cy+94} {cx+7},{cy+68}" fill="{TIE_PURPLE}" stroke="{INK}" stroke-width="2.8" stroke-linejoin="round"/>'
        if variant == "official" else ""
    )

    body_y0, body_y1 = cy + 34, cy + 128
    legs = (
        f'<path d="M {cx} {body_y1} L {cx-24} {body_y1+74}" stroke="{INK}" stroke-width="4.4" stroke-linecap="round"/>'
        f'<path d="M {cx} {body_y1} L {cx+24} {body_y1+74}" stroke="{INK}" stroke-width="4.4" stroke-linecap="round"/>'
    )

    extra = ""
    if pose == "pointer_right":
        arms = (
            f'<path d="M {cx} {body_y0+16} L {cx-28} {body_y0+58}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M {cx} {body_y0+16} L {cx+52} {body_y0-8}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
        )
        extra = f'<line x1="{cx+46}" y1="{body_y0-4}" x2="{cx+158}" y2="{body_y0-62}" stroke="{STICK_BROWN}" stroke-width="5.2" stroke-linecap="round"/>'
    elif pose == "book_read":
        arms = (
            f'<path d="M {cx} {body_y0+16} L {cx-26} {body_y0+46} L {cx+4} {body_y0+54}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M {cx} {body_y0+16} L {cx+34} {body_y0+42}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
        )
        extra = (
            f'<rect x="{cx+14}" y="{body_y0+20}" width="44" height="54" rx="4" transform="rotate(-12 {cx+36} {body_y0+46})" fill="{BOOK_MAROON}" stroke="{INK}" stroke-width="3.4"/>'
            f'<line x1="{cx+26}" y1="{body_y0+34}" x2="{cx+48}" y2="{body_y0+30}" stroke="#FDE68A" stroke-width="3"/>'
        )
    elif pose == "shocked_drop":
        arms = (
            f'<path d="M {cx} {body_y0+16} L {cx-44} {cy+6} L {cx-32} {cy-18}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M {cx} {body_y0+16} L {cx+44} {cy+6} L {cx+32} {cy-18}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    elif pose == "handing_cash":
        arms = (
            f'<path d="M {cx} {body_y0+16} L {cx-24} {body_y0+58}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M {cx} {body_y0+16} L {cx+64} {body_y0+18}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
        )
        extra = (
            f'<rect x="{cx+56}" y="{body_y0+4}" width="48" height="24" rx="3" transform="rotate(-8 {cx+80} {body_y0+16})" fill="{CASH_GREEN}" stroke="{INK}" stroke-width="3"/>'
            f'<text x="{cx+80}" y="{body_y0+21}" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="900" font-size="16" fill="{INK}">$</text>'
        )
    elif pose == "hands_on_hips":
        arms = (
            f'<path d="M {cx} {body_y0+16} L {cx-32} {body_y0+38} L {cx} {body_y0+62}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M {cx} {body_y0+16} L {cx+32} {body_y0+38} L {cx} {body_y0+62}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    else:  # pointing_up_stat
        arms = (
            f'<path d="M {cx} {body_y0+16} L {cx-26} {body_y0+56}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M {cx} {body_y0+16} L {cx+42} {body_y0-28}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
        )

    return f"""
    <g id="{uid}-char" transform="translate({cx},{cy}) scale({scale}) translate({-cx},{-cy})">
      {legs}
      <line x1="{cx}" y1="{body_y0}" x2="{cx}" y2="{body_y1}" stroke="{INK}" stroke-width="4.6" stroke-linecap="round"/>
      {tie}
      {arms}
      {extra}
      <circle cx="{cx}" cy="{cy}" r="35" fill="{SKIN}" stroke="{INK}" stroke-width="4.2"/>
      {hair_path}
      {eyes}
      {mouth}
    </g>"""


def draw_money_bag(x: float, y: float, s: float = 1.0, label: str = "$") -> str:
    return f"""
    <g transform="translate({x},{y}) scale({s})">
      <path d="M -18 -34 L 18 -34 L 10 -14 L -10 -14 Z" fill="{BAG_GREEN}" stroke="{INK}" stroke-width="3.6" stroke-linejoin="round"/>
      <path d="M -12 -14 C -42 2, -46 56, 0 56 C 46 56, 42 2, 12 -14 Z" fill="{BAG_GREEN}" stroke="{INK}" stroke-width="3.8"/>
      <line x1="-13" y1="-15" x2="13" y2="-15" stroke="#B45309" stroke-width="5" stroke-linecap="round"/>
      <text x="0" y="34" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="900" font-size="34" fill="{CASH_DARK}">{label}</text>
    </g>"""


def draw_motorcycle(x: float, y: float, s: float = 1.0, locked: bool = False) -> str:
    lock = (
        '<circle cx="58" cy="24" r="14" fill="#F97316" stroke="#111" stroke-width="3"/>'
        '<line x1="-22" y1="30" x2="58" y2="24" stroke="#6B7280" stroke-width="5" stroke-dasharray="6,4"/>'
        if locked else ""
    )
    return f"""
    <g transform="translate({x},{y}) scale({s})">
      <circle cx="-48" cy="36" r="24" fill="#374151" stroke="{INK}" stroke-width="4"/>
      <circle cx="-48" cy="36" r="11" fill="#E5E7EB" stroke="{INK}" stroke-width="3"/>
      <circle cx="52" cy="36" r="24" fill="#374151" stroke="{INK}" stroke-width="4"/>
      <circle cx="52" cy="36" r="11" fill="#E5E7EB" stroke="{INK}" stroke-width="3"/>
      <path d="M -48 36 L -12 8 L 28 8 L 52 36 M -12 8 L -28 -14 L 18 -14 L 38 6" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M -22 -14 L 14 -14 L 26 2 L -8 2 Z" fill="#EF4444" stroke="{INK}" stroke-width="3.5"/>
      <path d="M 24 -22 L 42 -22 L 32 4" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>
      {lock}
    </g>"""


def draw_bank_building(x: float, y: float, s: float = 1.0) -> str:
    return f"""
    <g transform="translate({x},{y}) scale({s})">
      <rect x="-85" y="70" width="170" height="14" fill="#CBD5E1" stroke="{INK}" stroke-width="3.5"/>
      <rect x="-72" y="-30" width="144" height="100" fill="#E2E8F0" stroke="{INK}" stroke-width="3.8"/>
      <polygon points="-86,-30 0,-80 86,-30" fill="#94A3B8" stroke="{INK}" stroke-width="3.8" stroke-linejoin="round"/>
      <rect x="-56" y="-22" width="18" height="92" fill="#F8FAFC" stroke="{INK}" stroke-width="3"/>
      <rect x="-9" y="-22" width="18" height="92" fill="#F8FAFC" stroke="{INK}" stroke-width="3"/>
      <rect x="38" y="-22" width="18" height="92" fill="#F8FAFC" stroke="{INK}" stroke-width="3"/>
      <text x="0" y="-42" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="900" font-size="22" fill="{INK}">BANK</text>
    </g>"""


def draw_debt_chain(x: float, y: float, label: str = "%") -> str:
    return f"""
    <g transform="translate({x},{y})">
      <line x1="-90" y1="8" x2="0" y2="8" stroke="#4B5563" stroke-width="6" stroke-dasharray="10,6" stroke-linecap="round"/>
      <circle cx="28" cy="0" r="34" fill="{ORANGE_DEBT}" stroke="{INK}" stroke-width="4"/>
      <text x="28" y="13" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="900" font-size="38" fill="{INK}">{label}</text>
    </g>"""


def _pick_stickman_mode(sh: dict, idx: int) -> str:
    st = sh.get("shot_type", "")
    txt = sh.get("text", "").lower()
    if any(k in txt for k in ("manager", "customer", "lender", "bank", "three", "signed", "discount")):
        return ("dual_stickman_deal", "ctrlf_report_stickman")[idx % 2]
    if st in ("bar_waterfall", "ledger_receipt") or any(k in txt for k in ("margin", "percent", "check", "numbers", "gross", "profit")):
        return ("table_pointer_stickman", "whiteboard_curve_stickman")[idx % 2]
    if st == "stat_slam":
        return "yellow_marker_slam"
    if any(k in txt for k in ("bike", "motorcycle", "showroom", "unsold", "cash", "cost", "floorplan", "interest", "inventory")):
        return ("metaphor_props_scene", "table_pointer_stickman")[idx % 2]
    modes = (
        "table_pointer_stickman",
        "ctrlf_report_stickman",
        "metaphor_props_scene",
        "yellow_marker_slam",
        "dual_stickman_deal",
        "whiteboard_curve_stickman",
    )
    return modes[idx % len(modes)]


def build_stickman_chapter_html(
    ch_sb: dict,
    ch_time: dict,
    shots_in_ch: list[dict],
    width: int,
    height: int,
    has_art_dir: bool = False,
) -> tuple[str, list[dict], set[str]]:
    """Render a Casual Finance (@CasuallyFinance) pure-white 2D stickman chapter.
    Prioritizes unique AI-generated 16:9 stickman artwork per 5s beat when available.
    """
    import html as _html

    cid = f"ch{ch_sb['index']:02d}"
    ch_start = float(ch_time["start"])
    ch_end = float(ch_time["end"])
    ch_dur = round(max(3.0, ch_end - ch_start), 2)
    scale = width / 1280.0

    sfx_events: list[dict] = [{"t": round(ch_start + 0.05, 2), "kind": "whoosh"}]
    anim_js = [f'tl.fromTo("#{cid}-prog", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {ch_dur:.2f}, ease: "none" }}, 0);']
    shot_divs: list[str] = []
    used_art: set[str] = set()
    prev_sid = None
    last_whoosh_abs = ch_start

    for si, sh in enumerate(shots_in_ch):
        s0 = round(max(0.0, float(sh["start"]) - ch_start), 3)
        s1 = ch_dur if si == len(shots_in_ch) - 1 else round(min(ch_dur, float(sh["end"]) - ch_start), 3)
        sd = round(max(0.8, s1 - s0), 3)
        sid = f"{cid}_sm{si}"

        txt_raw = str(sh.get("text", "")).strip()
        hero_raw = str(sh.get("hero", "")).strip()
        hero = _html.escape(hero_raw[:24])
        tag = _html.escape(str(sh.get("tag", ""))[:18])
        accent = sh.get("accent", "green")
        is_red = accent == "red"
        hi_col = "#FEE2E2" if is_red else "#FDE047"
        box_col = "#991B1B" if is_red else "#14532D"
        art_file = str(sh.get("art_file", "")) if has_art_dir else ""

        if prev_sid:
            anim_js.append(f'tl.set("#{prev_sid}", {{ opacity: 0, visibility: "hidden" }}, {s0:.3f});')
        anim_js.append(f'tl.set("#{sid}", {{ visibility: "visible", opacity: 1 }}, {s0:.3f});')

        abs_t = round(ch_start + s0, 2)
        if art_file:
            used_art.add(art_file)
            safe_u = _html.escape(art_file, quote=True)
            # Dynamic varied camera moves so every 5s bespoke illustration feels alive
            moves = [
                f'tl.fromTo("#{sid}-img", {{ scale: 1.0, x: 0 }}, {{ scale: 1.09, x: {int(-18*scale)}, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});',
                f'tl.fromTo("#{sid}-img", {{ scale: 1.09, x: {int(16*scale)} }}, {{ scale: 1.0, x: 0, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});',
                f'tl.fromTo("#{sid}-img", {{ scale: 1.04, y: {int(-10*scale)} }}, {{ scale: 1.11, y: {int(10*scale)}, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});',
                f'tl.fromTo("#{sid}-img", {{ scale: 1.02, x: {int(-14*scale)} }}, {{ scale: 1.08, x: {int(14*scale)}, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});',
            ]
            if si > 0:
                anim_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0.2, x: {int((38 if si%2==0 else -38)*scale)} }}, {{ opacity: 1, x: 0, duration: 0.22, ease: "power2.out" }}, {s0:.3f});')
            anim_js.append(moves[si % len(moves)])
            badge_html = ""
            if hero:
                anim_js.append(f'tl.fromTo("#{sid}-badge", {{ scale: 0.8, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.28, ease: "back.out(1.6)" }}, {s0 + 0.35:.3f});')
                sfx_events.append({"t": round(abs_t + 0.35, 2), "kind": "pop" if is_red else "ding"})
                tag_span = f'<div class="btag" style="color:{box_col};">{tag}</div>' if tag else ""
                badge_html = f'<div id="{sid}-badge" class="wb-float-badge" style="border-left:6px solid {box_col}; background:{hi_col};">{tag_span}<div class="bval">{hero}</div></div>'
            elif abs_t - last_whoosh_abs >= 3.5:
                sfx_events.append({"t": abs_t, "kind": "whoosh"})
                last_whoosh_abs = abs_t

            body = f'<div id="{sid}-img" class="wb-art-bg" style="background-image:url(\'../assets/art/{safe_u}\');" data-layout-ignore="true"></div>{badge_html}'
            shot_divs.append(f'<div id="{sid}" class="shot-layer" data-layout-allow-overflow="true">{body}</div>')
            prev_sid = sid
            continue

        # Offline SVG fallback path when no AI image generated
        mode = _pick_stickman_mode(sh, si)
        if not hero:
            hero = _html.escape(" ".join(txt_raw.split()[:3]).upper()[:24] or "KEY POINT")
        if not tag:
            tag = "DATA CHECK"

        anim_js.append(f'tl.fromTo("#{sid}", {{ scale: 0.985, opacity: 0.35 }}, {{ scale: 1.0, opacity: 1, duration: 0.18, ease: "power2.out" }}, {s0:.3f});')

        if mode in ("yellow_marker_slam", "whiteboard_curve_stickman"):
            sfx_events.append({"t": abs_t, "kind": "pop" if is_red else "ding"})
        elif mode == "ctrlf_report_stickman":
            sfx_events.append({"t": abs_t, "kind": "typing"})
        elif mode == "table_pointer_stickman":
            sfx_events.append({"t": abs_t, "kind": "click"})
        elif abs_t - last_whoosh_abs >= 2.8:
            sfx_events.append({"t": abs_t, "kind": "whoosh"})
            last_whoosh_abs = abs_t

        if mode == "table_pointer_stickman":
            bars = (sh.get("bars") or [])[:3]
            rows_markup = []
            for bi, b in enumerate(bars):
                bl = _html.escape(str(b.get("label", "METRIC"))[:18])
                bv = _html.escape(str(b.get("value", "100%"))[:16])
                hl_cls = "trow-hl" if bi == 1 else "trow"
                rows_markup.append(f'<div class="{hl_cls}"><span>{bl}</span><span>{bv}</span></div>')
            char_svg = (
                f'<svg viewBox="0 0 420 420" class="char-ov">'
                f'{draw_money_bag(335, 330, 0.88, "$")}'
                f'{draw_money_bag(380, 345, 0.72, "$")}'
                f'{draw_stickman(150, 125, 1.05, "pointer_right", "worried" if is_red else "neutral", "narrator", sid)}'
                f'</svg>'
            )
            anim_js.append(f'tl.fromTo("#{sid}-tbl", {{ y: 18, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.26, ease: "power2.out" }}, {s0 + 0.06:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-ov", {{ scale: 0.78, y: 24, opacity: 0 }}, {{ scale: 1, y: 0, opacity: 1, duration: 0.30, ease: "back.out(1.6)" }}, {s0 + min(0.75, sd*0.35):.3f});')
            body = f"""
              <div id="{sid}-tbl" class="wb-card right-panel">
                <div class="wb-hdr">FINANCIAL REPORT &bull; {tag}</div>
                {"".join(rows_markup)}
                <div class="red-box-callout">{hero}</div>
              </div>
              <div id="{sid}-ov" class="left-char-ov" data-layout-allow-overflow="true">{char_svg}</div>"""

        elif mode == "ctrlf_report_stickman":
            words_list = txt_raw.split()
            mid = max(2, len(words_list) // 2)
            p1 = _html.escape(" ".join(words_list[:mid]))
            p2 = _html.escape(" ".join(words_list[mid:]))
            search_kw = _html.escape(hero.split()[0] if hero else "MARGIN")
            char_svg = f'<svg viewBox="0 0 320 400" class="char-ov">{draw_stickman(155, 118, 1.04, "book_read", "neutral", "narrator", sid)}</svg>'
            anim_js.append(f'tl.fromTo("#{sid}-doc", {{ x: 34, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.26, ease: "power2.out" }}, {s0 + 0.05:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-charbox", {{ scale: 0.85, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.28, ease: "back.out(1.5)" }}, {s0 + 0.22:.3f});')
            body = f"""
              <div id="{sid}-charbox" class="left-char-sm">{char_svg}</div>
              <div id="{sid}-doc" class="doc-sheet">
                <div class="ctrlf-bar">Ctrl+F &nbsp;|&nbsp; <b>{search_kw}</b> &nbsp; 1 / 14</div>
                <div class="doc-meta">CASE FILE &mdash; VERIFIED BREAKDOWN</div>
                <p class="doc-p">{p1} <span class="marker-hi" style="background:{hi_col};">{p2}</span></p>
              </div>"""

        elif mode == "metaphor_props_scene":
            low = txt_raw.lower()
            is_bike = any(k in low for k in ("bike", "motorcycle", "showroom", "inventory", "unsold"))
            is_bank = any(k in low for k in ("bank", "lender", "loan", "interest", "floorplan"))
            if is_bike:
                props_svg = draw_motorcycle(520, 250, 1.45, locked=True) + draw_debt_chain(690, 290, "%") + draw_motorcycle(790, 240, 1.15, locked=False)
                c_pose, c_expr = "shocked_drop", "worried"
            elif is_bank:
                props_svg = draw_bank_building(650, 220, 1.35) + draw_money_bag(490, 285, 0.9, "$") + draw_debt_chain(570, 305, "%")
                c_pose, c_expr = "hands_on_hips", "worried"
            else:
                props_svg = draw_money_bag(515, 275, 1.05, "$") + draw_money_bag(635, 285, 0.92, "$") + draw_money_bag(745, 295, 0.85, "$")
                c_pose, c_expr = "hands_on_hips", "smile_closed" if not is_red else "shocked"
            scene_svg = (
                f'<svg viewBox="0 0 960 440" class="full-svg">'
                f'<line x1="60" y1="365" x2="900" y2="365" stroke="#E5E7EB" stroke-width="5" stroke-linecap="round"/>'
                f'{draw_stickman(230, 130, 1.08, c_pose, c_expr, "narrator", sid)}'
                f'{props_svg}'
                f'</svg>'
            )
            anim_js.append(f'tl.fromTo("#{sid}-sc", {{ scale: 0.92, opacity: 0 }}, {{ scale: 1.0, opacity: 1, duration: 0.30, ease: "back.out(1.4)" }}, {s0 + 0.08:.3f});')
            body = f"""
              <div class="top-marker-pill"><span style="background:{hi_col}; padding:4px 14px;">{tag}: {hero}</span></div>
              <div id="{sid}-sc" class="center-svg-wrap">{scene_svg}</div>"""

        elif mode == "dual_stickman_deal":
            scene_svg = (
                f'<svg viewBox="0 0 960 440" class="full-svg">'
                f'<line x1="60" y1="365" x2="900" y2="365" stroke="#E5E7EB" stroke-width="5" stroke-linecap="round"/>'
                f'{draw_stickman(250, 132, 1.08, "handing_cash", "smile_closed" if si%2==0 else "neutral", "official", f"{sid}a")}'
                f'{draw_money_bag(490, 300, 0.88, "$")}'
                f'{draw_stickman(700, 132, 1.08, "hands_on_hips", "shocked" if is_red else "neutral", "narrator", sid)}'
                f'</svg>'
            )
            anim_js.append(f'tl.fromTo("#{sid}-sc", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.28, ease: "power2.out" }}, {s0 + 0.06:.3f});')
            body = f"""
              <div class="top-marker-pill"><span style="background:{hi_col}; padding:4px 14px;">{hero}</span></div>
              <div id="{sid}-sc" class="center-svg-wrap">{scene_svg}</div>"""

        elif mode == "whiteboard_curve_stickman":
            pts = "30,70 150,82 270,130 390,175 510,215" if is_red else "30,215 150,185 270,135 390,95 510,55"
            cx_c, cy_c = ("495", "205") if is_red else ("495", "60")
            anim_js.append(f'tl.fromTo("#{sid}-ln", {{ strokeDashoffset: 680 }}, {{ strokeDashoffset: 0, duration: 0.85, ease: "power2.out" }}, {s0 + 0.12:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-cir", {{ scale: 0.5, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.3, ease: "back.out(1.7)" }}, {s0 + 0.78:.3f});')
            char_svg = f'<svg viewBox="0 0 320 400" class="char-ov">{draw_stickman(150, 125, 1.05, "pointing_up_stat", "worried" if is_red else "neutral", "narrator", sid)}</svg>'
            body = f"""
              <div class="left-char-sm">{char_svg}</div>
              <div class="wb-card right-panel">
                <div class="wb-hdr">{tag} &mdash; <span style="color:{box_col};">{hero}</span></div>
                <svg viewBox="0 0 560 250" class="trend-wb">
                  <line x1="20" y1="60" x2="540" y2="60" stroke="#E5E7EB" stroke-width="2"/>
                  <line x1="20" y1="130" x2="540" y2="130" stroke="#E5E7EB" stroke-width="2"/>
                  <line x1="20" y1="200" x2="540" y2="200" stroke="#E5E7EB" stroke-width="2"/>
                  <polyline id="{sid}-ln" fill="none" stroke="{box_col}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="680" stroke-dashoffset="680" points="{pts}"/>
                  <ellipse id="{sid}-cir" cx="{cx_c}" cy="{cy_c}" rx="42" ry="30" fill="none" stroke="#EF4444" stroke-width="6" opacity="0"/>
                </svg>
              </div>"""

        else:  # yellow_marker_slam
            anim_js.append(f'tl.fromTo("#{sid}-hl", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.42, ease: "power2.out" }}, {s0 + 0.12:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-ch", {{ x: -24, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.28, ease: "back.out(1.4)" }}, {s0 + 0.08:.3f});')
            char_svg = f'<svg viewBox="0 0 320 400" class="char-ov">{draw_stickman(155, 128, 1.05, "pointing_up_stat", "shocked" if is_red else "smile_closed", "narrator", sid)}</svg>'
            body = f"""
              <div id="{sid}-ch" class="left-char-sm">{char_svg}</div>
              <div class="slam-wb">
                <div class="slam-kicker" style="border-color:{box_col}; color:{box_col};">{tag}</div>
                <div class="slam-num-wrap">
                  <div id="{sid}-hl" class="marker-bg" style="background:{hi_col};"></div>
                  <span class="slam-num">{hero}</span>
                </div>
              </div>"""

        shot_divs.append(f'<div id="{sid}" class="shot-layer" data-layout-allow-overflow="true">{body}</div>')
        prev_sid = sid

    if prev_sid:
        anim_js.append(f'tl.set("#{prev_sid}", {{ opacity: 1 }}, {max(0.0, ch_dur - 0.02):.3f});')

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<link rel="stylesheet" href="../assets/fonts/fonts.css" />
<script src="../assets/vendor/gsap.min.js"></script>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: #FFFFFF; color: #111111; font-family: 'Inter', sans-serif; }}
  .stage {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; background: #FFFFFF; }}
  .shot-layer {{ position: absolute; inset: 0; opacity: 0; visibility: hidden; overflow: hidden; background: #FFFFFF; }}
  .wb-art-bg {{ position: absolute; inset: 0; width: 100%; height: 100%; background-size: cover; background-position: center; }}
  .wb-float-badge {{ position: absolute; left: {int(48*scale)}px; top: {int(44*scale)}px; padding: {int(10*scale)}px {int(20*scale)}px; border-radius: {int(10*scale)}px; box-shadow: 0 {int(10*scale)}px {int(26*scale)}px rgba(0,0,0,0.18); z-index: 8; }}
  .btag {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(19*scale)}px; letter-spacing: 1px; }}
  .bval {{ font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(38*scale)}px; color: #111111; line-height: 1.05; }}
  .left-char-ov {{ position: absolute; left: {int(46*scale)}px; bottom: {int(108*scale)}px; width: {int(440*scale)}px; height: {int(440*scale)}px; z-index: 6; pointer-events: none; }}
  .left-char-sm {{ position: absolute; left: {int(44*scale)}px; bottom: {int(110*scale)}px; width: {int(320*scale)}px; height: {int(410*scale)}px; z-index: 5; }}
  .char-ov, .full-svg, .trend-wb {{ width: 100%; height: 100%; display: block; }}
  .center-svg-wrap {{ position: absolute; left: 50%; top: 51%; transform: translate(-50%, -50%); width: 88%; height: 70%; }}
  .top-marker-pill {{ position: absolute; left: 50%; top: {int(44*scale)}px; transform: translateX(-50%); font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(34*scale)}px; color: #111111; white-space: nowrap; z-index: 7; }}
  .wb-card {{ background: #FFFFFF; border: 3px solid #111111; border-radius: {int(14*scale)}px; padding: {int(24*scale)}px; box-shadow: 0 {int(10*scale)}px {int(26*scale)}px rgba(0,0,0,0.08); }}
  .right-panel {{ position: absolute; right: {int(64*scale)}px; top: 44%; transform: translateY(-50%); width: {int(730*scale)}px; z-index: 3; }}
  .wb-hdr {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(21*scale)}px; color: #374151; border-bottom: 2px solid #E5E7EB; padding-bottom: {int(10*scale)}px; margin-bottom: {int(14*scale)}px; }}
  .trow, .trow-hl {{ display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(24*scale)}px; padding: {int(12*scale)}px {int(14*scale)}px; border-radius: 6px; margin-bottom: 8px; }}
  .trow {{ background: #F8FAFC; color: #1F2937; }}
  .trow-hl {{ background: #FEF08A; color: #111111; border: 2px solid #EAB308; }}
  .red-box-callout {{ display: inline-block; margin-top: {int(10*scale)}px; border: 4px solid #EF4444; background: #FEF2F2; color: #991B1B; font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(28*scale)}px; padding: 6px 18px; border-radius: 6px; }}
  .doc-sheet {{ position: absolute; right: {int(60*scale)}px; top: 44%; transform: translateY(-50%); width: {int(780*scale)}px; background: #F8FAFC; border: 3px solid #111111; border-radius: {int(12*scale)}px; padding: {int(28*scale)}px; box-shadow: 0 12px 28px rgba(0,0,0,0.09); }}
  .ctrlf-bar {{ display: inline-block; border: 4px solid #EF4444; background: #FFFFFF; color: #111111; font-family: 'JetBrains Mono', monospace; font-size: {int(20*scale)}px; padding: 6px 16px; border-radius: 6px; margin-bottom: {int(14*scale)}px; }}
  .doc-meta {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(19*scale)}px; color: #6B7280; margin-bottom: {int(12*scale)}px; }}
  .doc-p {{ font-family: 'Inter', sans-serif; font-weight: 700; font-size: {int(26*scale)}px; line-height: 1.45; color: #111111; }}
  .marker-hi {{ padding: 2px 6px; border-radius: 4px; }}
  .slam-wb {{ position: absolute; right: {int(80*scale)}px; top: 44%; transform: translateY(-50%); width: {int(760*scale)}px; text-align: left; }}
  .slam-kicker {{ display: inline-block; font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(24*scale)}px; border: 3px solid; border-radius: 8px; padding: 6px 16px; margin-bottom: {int(18*scale)}px; }}
  .slam-num-wrap {{ position: relative; display: inline-block; padding: {int(8*scale)}px {int(20*scale)}px; }}
  .marker-bg {{ position: absolute; inset: 0; border-radius: 8px; transform-origin: left center; z-index: 0; }}
  .slam-num {{ position: relative; z-index: 2; font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(78*scale)}px; line-height: 1.05; color: #111111; letter-spacing: -2px; }}
  .progress-bar {{ position: absolute; left: {int(52*scale)}px; right: {int(52*scale)}px; top: {int(18*scale)}px; height: 5px; background: #E5E7EB; border-radius: 3px; z-index: 20; }}
  .progress-fill {{ width: 100%; height: 100%; background: #16A34A; transform-origin: left center; transform: scaleX(0); }}
</style></head>
<body>
<div id="root" data-composition-id="{cid}" data-start="0" data-duration="{ch_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  <div class="stage">
    {"".join(shot_divs)}
    <div class="progress-bar" data-layout-ignore="true"><div id="{cid}-prog" class="progress-fill"></div></div>
  </div>
</div>
<script>
(function() {{
  const tl = gsap.timeline({{ paused: true }});
  {" ".join(anim_js)}
  window.__timelines = window.__timelines || {{}};
  window.__timelines["{cid}"] = tl;
}})();
</script>
</body></html>"""
    return doc, sfx_events, used_art

