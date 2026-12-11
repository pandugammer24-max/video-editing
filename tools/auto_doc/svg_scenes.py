"""Money Mechanics Dark Editorial 2D SVG Scene Engine.

Produces crisp, resolution-independent 2D editorial cartoon illustrations
on #0E1014 obsidian backgrounds with thick dark outlines, restrained
pastel fills, and Profit Emerald / Steel Blue / Loss Red accents.
Includes the locked 45-year-old owner avatar across distinct ownership poses.
"""

from __future__ import annotations

AVATAR_COLORS = {
    "skin": "#F2C8AC",
    "skin_shadow": "#DDA685",
    "hair": "#5D4037",
    "hair_hi": "#795548",
    "blazer": "#1E2D40",
    "blazer_dark": "#15202E",
    "shirt": "#EEF2F7",
    "shirt_shadow": "#CBD5E1",
    "trousers": "#262B34",
    "shoes": "#6B4423",
    "outline": "#090B0E",
}


def _owner_head(cx: float, cy: float, scale: float = 1.0, mood: str = "calm", flip: bool = False) -> str:
    c = AVATAR_COLORS
    brow_y = cy - 12 if mood == "calm" else cy - 14
    mouth = (
        f'<path d="M {cx-10} {cy+20} Q {cx} {cy+26} {cx+12} {cy+19}" fill="none" stroke="{c["outline"]}" stroke-width="3.2" stroke-linecap="round"/>'
        if mood == "smile"
        else f'<path d="M {cx-9} {cy+21} Q {cx} {cy+20} {cx+10} {cy+21}" fill="none" stroke="{c["outline"]}" stroke-width="3.2" stroke-linecap="round"/>'
    )
    tx = f' transform="translate({cx*2 if flip else 0},0) scale({-1 if flip else 1},1)"' if flip else ""
    return f"""
    <g{tx} transform-origin="{cx} {cy}">
      <g transform="translate({cx},{cy}) scale({scale}) translate({-cx},{-cy})">
        <!-- Neck -->
        <path d="M {cx-18} {cy+34} L {cx-16} {cy+56} L {cx+16} {cy+56} L {cx+18} {cy+34} Z"
              fill="{c['skin_shadow']}" stroke="{c['outline']}" stroke-width="3.2"/>
        <!-- Ear -->
        <ellipse cx="{cx-35}" cy="{cy+4}" rx="7" ry="11" fill="{c['skin_shadow']}" stroke="{c['outline']}" stroke-width="3"/>
        <!-- Face -->
        <path d="M {cx-34} {cy-22} C {cx-35} {cy+20}, {cx-22} {cy+42}, {cx+2} {cy+42}
                 C {cx+26} {cy+42}, {cx+34} {cy+18}, {cx+33} {cy-22} Z"
              fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3.4"/>
        <!-- Messy brown hair -->
        <path d="M {cx-38} {cy-10} C {cx-42} {cy-48}, {cx-15} {cy-62}, {cx+14} {cy-56}
                 C {cx+36} {cy-52}, {cx+42} {cy-30}, {cx+35} {cy-16}
                 L {cx+26} {cy-30} L {cx+14} {cy-24} L {cx+4} {cy-34}
                 L {cx-12} {cy-25} L {cx-24} {cy-30} L {cx-32} {cy-8} Z"
              fill="{c['hair']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
        <path d="M {cx-18} {cy-44} Q {cx} {cy-52} {cx+16} {cy-43}" fill="none" stroke="{c['hair_hi']}" stroke-width="3" stroke-linecap="round"/>
        <!-- Minimal features -->
        <path d="M {cx-18} {brow_y} Q {cx-10} {brow_y-4} {cx-3} {brow_y-1}" fill="none" stroke="{c['outline']}" stroke-width="3" stroke-linecap="round"/>
        <path d="M {cx+6} {brow_y-1} Q {cx+14} {brow_y-4} {cx+22} {brow_y}" fill="none" stroke="{c['outline']}" stroke-width="3" stroke-linecap="round"/>
        <circle cx="{cx-10}" cy="{cy-2}" r="3.2" fill="{c['outline']}"/>
        <circle cx="{cx+14}" cy="{cy-2}" r="3.2" fill="{c['outline']}"/>
        <path d="M {cx+2} {cy-1} L {cx+5} {cy+10} L {cx-1} {cy+12}" fill="none" stroke="{c['outline']}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        {mouth}
      </g>
    </g>"""


def balcony_owner(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="{uid}-glow" cx="46%" cy="55%" r="52%">
          <stop offset="0%" stop-color="#22C55E" stop-opacity="0.20"/>
          <stop offset="100%" stop-color="#0E1014" stop-opacity="0"/>
        </radialGradient>
        <linearGradient id="{uid}-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#141923"/>
          <stop offset="100%" stop-color="#0E1014"/>
        </linearGradient>
      </defs>
      <rect width="900" height="720" fill="url(#{uid}-sky)"/>
      <circle id="{uid}-aura" cx="420" cy="390" r="320" fill="url(#{uid}-glow)"/>
      <!-- Window frame & balcony railing -->
      <rect x="48" y="36" width="90" height="580" fill="#18202C" stroke="{c['outline']}" stroke-width="3.5"/>
      <path d="M 138 350 L 760 350 L 760 366 L 138 366 Z" fill="#2A3240" stroke="{c['outline']}" stroke-width="3.2"/>
      <g stroke="{c['outline']}" stroke-width="3" fill="#202733">
        <rect x="190" y="366" width="10" height="240"/>
        <rect x="260" y="366" width="10" height="240"/>
        <rect x="330" y="366" width="10" height="240"/>
        <rect x="400" y="366" width="10" height="240"/>
        <rect x="470" y="366" width="10" height="240"/>
        <rect x="540" y="366" width="10" height="240"/>
        <rect x="610" y="366" width="10" height="240"/>
        <rect x="680" y="366" width="10" height="240"/>
      </g>
      <rect x="100" y="600" width="700" height="120" fill="#13171E" stroke="{c['outline']}" stroke-width="3.2"/>
      <!-- Lounge chair -->
      <path d="M 150 385 L 285 520 L 455 520 L 495 570 L 245 575 L 120 400 Z" fill="#2B3340" stroke="{c['outline']}" stroke-width="3.5" stroke-linejoin="round"/>
      <!-- Businessman avatar reclined -->
      <g id="{uid}-avatar">
        <!-- Legs in dark charcoal trousers -->
        <path d="M 305 495 L 440 465 L 548 535 L 522 572 L 420 518 L 295 545 Z" fill="{c['trousers']}" stroke="{c['outline']}" stroke-width="3.5" stroke-linejoin="round"/>
        <!-- Brown leather shoe -->
        <path d="M 538 535 L 598 518 C 614 516 616 540 598 552 L 540 572 Z" fill="{c['shoes']}" stroke="{c['outline']}" stroke-width="3.4"/>
        <!-- Slightly chubby torso in light shirt & dark navy blazer -->
        <path d="M 192 346 C 218 332 280 342 308 386 L 336 498 L 240 532 L 178 408 Z" fill="{c['blazer']}" stroke="{c['outline']}" stroke-width="3.6" stroke-linejoin="round"/>
        <path d="M 244 358 L 295 406 L 306 490 L 266 496 L 234 398 Z" fill="{c['shirt']}" stroke="{c['outline']}" stroke-width="3"/>
        <!-- Tablet illuminated -->
        <g id="{uid}-tablet">
          <polygon points="335,346 446,318 418,418 310,432" fill="#DCE6F2" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
          <polygon points="344,356 432,332 410,408 322,420" fill="#22C55E" fill-opacity="0.22"/>
          <path d="M 350 385 L 372 374 L 388 380 L 415 352" fill="none" stroke="#22C55E" stroke-width="4" stroke-linecap="round"/>
        </g>
        <!-- Blazer arm holding tablet -->
        <path d="M 206 392 L 264 446 L 348 414 L 344 390 L 274 412 L 234 374 Z" fill="{c['blazer_dark']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
        <circle cx="352" cy="402" r="14" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3"/>
        {_owner_head(232, 314, scale=1.05, mood="smile")}
      </g>
      <!-- Coffee side table -->
      <rect x="86" y="542" width="110" height="16" rx="4" fill="#262D38" stroke="{c['outline']}" stroke-width="3"/>
      <rect x="132" y="558" width="16" height="86" fill="#1F252E" stroke="{c['outline']}" stroke-width="3"/>
      <rect x="122" y="504" width="38" height="38" rx="6" fill="#3B4252" stroke="{c['outline']}" stroke-width="3"/>
    </svg>"""


def desk_audit(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="{uid}-bg" cx="42%" cy="45%" r="60%">
          <stop offset="0%" stop-color="#1D2736"/>
          <stop offset="100%" stop-color="#0E1014"/>
        </radialGradient>
      </defs>
      <rect width="900" height="720" fill="url(#{uid}-bg)"/>
      <!-- Frosted glass office partition -->
      <rect x="110" y="75" width="460" height="520" fill="#60A5FA" fill-opacity="0.08" stroke="#3B4758" stroke-width="4"/>
      <line x1="340" y1="75" x2="340" y2="595" stroke="#3B4758" stroke-width="4"/>
      <!-- Standing 45yo businessman holding steel-blue ledger binder -->
      <g id="{uid}-avatar">
        <rect x="242" y="428" width="44" height="190" rx="8" fill="{c['trousers']}" stroke="{c['outline']}" stroke-width="3.5"/>
        <rect x="294" y="428" width="44" height="190" rx="8" fill="{c['trousers']}" stroke="{c['outline']}" stroke-width="3.5"/>
        <path d="M 222 612 L 288 612 L 288 634 L 214 634 Z" fill="{c['shoes']}" stroke="{c['outline']}" stroke-width="3.2"/>
        <path d="M 294 612 L 364 612 L 364 634 L 294 634 Z" fill="{c['shoes']}" stroke="{c['outline']}" stroke-width="3.2"/>
        <!-- Blazer torso (slightly chubby frame) -->
        <path d="M 218 250 C 218 228 362 228 366 250 L 378 446 L 206 446 Z" fill="{c['blazer']}" stroke="{c['outline']}" stroke-width="3.8" stroke-linejoin="round"/>
        <polygon points="268,236 318,236 302,380 280,380" fill="{c['shirt']}" stroke="{c['outline']}" stroke-width="3"/>
        <!-- Steel-blue financial binder held in hands -->
        <g id="{uid}-binder">
          <rect x="276" y="314" width="118" height="82" rx="6" fill="#4B749F" stroke="{c['outline']}" stroke-width="3.5"/>
          <line x1="292" y1="316" x2="292" y2="394" stroke="#E2E8F0" stroke-width="5"/>
          <circle cx="272" cy="364" r="14" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3"/>
          <circle cx="386" cy="350" r="14" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3"/>
        </g>
        {_owner_head(292, 186, scale=1.08, mood="neutral")}
      </g>
    </svg>"""


def cashflow_storefront(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <rect width="900" height="720" fill="#0E1014"/>
      <!-- Cutaway small business studio building -->
      <rect x="240" y="155" width="440" height="310" fill="#1C232D" stroke="{c['outline']}" stroke-width="4"/>
      <rect x="220" y="130" width="480" height="36" fill="#2D3748" stroke="{c['outline']}" stroke-width="3.5"/>
      <rect x="258" y="178" width="404" height="270" fill="#232B36" stroke="{c['outline']}" stroke-width="3"/>
      <!-- Interior desk & lamp -->
      <rect x="380" y="362" width="160" height="14" fill="#475569" stroke="{c['outline']}" stroke-width="3"/>
      <rect x="396" y="376" width="12" height="72" fill="#334155" stroke="{c['outline']}" stroke-width="2.8"/>
      <rect x="512" y="376" width="12" height="72" fill="#334155" stroke="{c['outline']}" stroke-width="2.8"/>
      <rect x="435" y="302" width="54" height="44" rx="4" fill="#3B82F6" fill-opacity="0.25" stroke="{c['outline']}" stroke-width="3"/>
      <!-- Front glass door -->
      <rect x="262" y="294" width="66" height="154" fill="#64748B" fill-opacity="0.35" stroke="{c['outline']}" stroke-width="3.5"/>
      <!-- Subfloor overhead & tax drain pipes -->
      <rect x="200" y="465" width="520" height="22" fill="#2D3748" stroke="{c['outline']}" stroke-width="3.2"/>
      <path d="M 385 487 L 385 572 L 580 572" fill="none" stroke="#64748B" stroke-width="20" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 385 487 L 385 572 L 580 572" fill="none" stroke="{c['outline']}" stroke-width="4" stroke-dasharray="0"/>
      <path d="M 510 487 L 510 532 L 580 532" fill="none" stroke="#64748B" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Green inflow arrows (Revenue in door) -->
      <g id="{uid}-inflow">
        <path d="M 62 340 L 188 340" stroke="#22C55E" stroke-width="10" stroke-linecap="round"/>
        <polygon points="212,340 176,320 176,360" fill="#22C55E" stroke="{c['outline']}" stroke-width="2.8"/>
        <path d="M 92 385 L 222 385" stroke="#22C55E" stroke-width="8" stroke-linecap="round"/>
        <polygon points="244,385 212,368 212,402" fill="#22C55E" stroke="{c['outline']}" stroke-width="2.5"/>
        <rect x="112" y="274" width="56" height="36" rx="5" fill="#22C55E" stroke="{c['outline']}" stroke-width="3"/>
        <path d="M 112 274 L 140 296 L 168 274" fill="none" stroke="{c['outline']}" stroke-width="2.6"/>
      </g>
      <!-- Blue & Red cost drains out pipe -->
      <g id="{uid}-outflow">
        <rect x="615" y="514" width="52" height="34" rx="5" fill="#60A5FA" stroke="{c['outline']}" stroke-width="3"/>
        <rect x="688" y="548" width="52" height="34" rx="5" fill="#E5484D" stroke="{c['outline']}" stroke-width="3"/>
        <rect x="762" y="518" width="52" height="34" rx="5" fill="#E5484D" stroke="{c['outline']}" stroke-width="3"/>
      </g>
    </svg>"""


def topdown_invoices(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <rect width="900" height="720" fill="#0E1014"/>
      <radialGradient id="{uid}-desk" cx="56%" cy="46%" r="55%">
        <stop offset="0%" stop-color="#222731"/>
        <stop offset="100%" stop-color="#0E1014"/>
      </radialGradient>
      <rect width="900" height="720" fill="url(#{uid}-desk)"/>
      <!-- Red-tabbed folder -->
      <rect x="190" y="96" width="270" height="215" rx="10" fill="#2C333E" stroke="{c['outline']}" stroke-width="3.5" transform="rotate(-7 320 200)"/>
      <rect x="424" y="110" width="26" height="76" rx="4" fill="#E5484D" stroke="{c['outline']}" stroke-width="3" transform="rotate(-7 320 200)"/>
      <!-- Dark tablet screen -->
      <rect x="204" y="346" width="246" height="190" rx="14" fill="#181D25" stroke="{c['outline']}" stroke-width="4" transform="rotate(-14 320 440)"/>
      <rect x="224" y="366" width="206" height="148" rx="6" fill="#252E3C" stroke="{c['outline']}" stroke-width="2.5" transform="rotate(-14 320 440)"/>
      <!-- Crisp paper ledger invoice -->
      <g id="{uid}-paper" transform="rotate(8 610 280)">
        <rect x="492" y="112" width="250" height="340" rx="4" fill="#EAE6DC" stroke="{c['outline']}" stroke-width="3.6"/>
        <rect x="520" y="142" width="120" height="14" rx="2" fill="#CBD5E1"/>
        <rect x="520" y="190" width="194" height="196" fill="none" stroke="#94A3B8" stroke-width="2.5"/>
        <line x1="520" y1="226" x2="714" y2="226" stroke="#94A3B8" stroke-width="2"/>
        <line x1="520" y1="262" x2="714" y2="262" stroke="#94A3B8" stroke-width="2"/>
        <line x1="520" y1="298" x2="714" y2="298" stroke="#94A3B8" stroke-width="2"/>
        <line x1="520" y1="334" x2="714" y2="334" stroke="#94A3B8" stroke-width="2"/>
      </g>
      <!-- First-person owner sleeves & hands -->
      <g id="{uid}-hands">
        <path d="M 355 720 L 470 548 L 516 582 L 420 720 Z" fill="{c['blazer']}" stroke="{c['outline']}" stroke-width="3.6"/>
        <ellipse cx="512" cy="542" rx="34" ry="26" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3.2"/>
        <path d="M 740 720 L 668 504 L 724 484 L 826 720 Z" fill="{c['blazer']}" stroke="{c['outline']}" stroke-width="3.6"/>
        <ellipse cx="672" cy="466" rx="32" ry="38" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3.2"/>
      </g>
    </svg>"""


def midnight_office(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <rect width="900" height="720" fill="#0E1014"/>
      <radialGradient id="{uid}-lamp" cx="25%" cy="55%" r="48%">
        <stop offset="0%" stop-color="#E5484D" stop-opacity="0.22"/>
        <stop offset="100%" stop-color="#0E1014" stop-opacity="0"/>
      </radialGradient>
      <rect width="900" height="720" fill="url(#{uid}-lamp)"/>
      <!-- Wall clock at 12:00 -->
      <g id="{uid}-clock">
        <circle cx="195" cy="148" r="64" fill="#2A3444" stroke="{c['outline']}" stroke-width="4"/>
        <circle cx="195" cy="148" r="54" fill="#64748B" fill-opacity="0.35" stroke="{c['outline']}" stroke-width="2"/>
        <line x1="195" y1="148" x2="195" y2="104" stroke="{c['outline']}" stroke-width="4.5" stroke-linecap="round"/>
        <line x1="195" y1="148" x2="195" y2="118" stroke="#E5484D" stroke-width="3.5" stroke-linecap="round"/>
      </g>
      <!-- Dual illuminated monitors -->
      <rect x="66" y="302" width="196" height="175" rx="6" fill="#334155" stroke="{c['outline']}" stroke-width="4"/>
      <rect x="82" y="318" width="164" height="134" fill="#94A3B8" stroke="{c['outline']}" stroke-width="2.5"/>
      <rect x="280" y="324" width="206" height="162" rx="6" fill="#334155" stroke="{c['outline']}" stroke-width="4"/>
      <rect x="296" y="338" width="174" height="128" fill="#64748B" stroke="{c['outline']}" stroke-width="2.5"/>
      <!-- Desk & mug -->
      <rect x="44" y="540" width="540" height="28" fill="#242C38" stroke="{c['outline']}" stroke-width="3.5"/>
      <rect x="136" y="484" width="46" height="56" rx="6" fill="#475569" stroke="{c['outline']}" stroke-width="3.2"/>
      <!-- Over-the-shoulder owner silhouette with proper shoulders, chair & arm -->
      <g id="{uid}-avatar">
        <!-- Office chair back -->
        <rect x="448" y="458" width="128" height="240" rx="22" fill="#171B22" stroke="{c['outline']}" stroke-width="4"/>
        <!-- Seated back & shoulder -->
        <path d="M 358 388 C 415 368 492 396 522 478 L 538 720 L 328 720 L 340 475 Z" fill="{c['blazer']}" stroke="{c['outline']}" stroke-width="4"/>
        <!-- Left arm reaching keyboard -->
        <path d="M 352 418 L 246 502 L 266 530 L 368 468 Z" fill="{c['blazer_dark']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
        <ellipse cx="242" cy="518" rx="18" ry="12" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3"/>
        <!-- Shirt collar peek -->
        <path d="M 398 378 Q 422 394 446 378" fill="none" stroke="{c['shirt']}" stroke-width="7" stroke-linecap="round"/>
        {_owner_head(422, 326, scale=1.04, mood="neutral")}
      </g>
    </svg>"""


def sober_portrait(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="{uid}-redrim" cx="38%" cy="42%" r="58%">
          <stop offset="0%" stop-color="#E5484D" stop-opacity="0.22"/>
          <stop offset="100%" stop-color="#0E1014" stop-opacity="0"/>
        </radialGradient>
      </defs>
      <rect width="900" height="720" fill="#0E1014"/>
      <rect width="900" height="720" fill="url(#{uid}-redrim)"/>
      <g id="{uid}-avatar">
        <!-- Prominent chest/shoulders portrait with tailored lapels & V-neck shirt -->
        <path d="M 218 432 C 254 374 470 374 514 436 L 560 720 L 176 720 Z" fill="{c['blazer']}" stroke="{c['outline']}" stroke-width="4.5" stroke-linejoin="round"/>
        <!-- Crisp V-neck shirt -->
        <polygon points="312,386 426,386 382,688 352,688" fill="{c['shirt']}" stroke="{c['outline']}" stroke-width="3.5"/>
        <!-- Left & right blazer lapels -->
        <polygon points="312,386 276,434 306,496 352,688" fill="{c['blazer_dark']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
        <polygon points="426,386 462,434 432,496 382,688" fill="{c['blazer_dark']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
        <!-- Shirt collar flaps -->
        <polygon points="312,386 346,422 332,442 296,404" fill="{c['shirt_shadow']}" stroke="{c['outline']}" stroke-width="3"/>
        <polygon points="426,386 392,422 406,442 442,404" fill="{c['shirt_shadow']}" stroke="{c['outline']}" stroke-width="3"/>
        <!-- Crimson rim accent on left shoulder -->
        <path d="M 216 440 L 180 716" stroke="#E5484D" stroke-width="7" stroke-linecap="round"/>
        {_owner_head(369, 304, scale=1.55, mood="neutral")}
        <!-- Forearm & hand resting at chin -->
        <path d="M 386 584 L 420 422 L 456 440 L 434 612 Z" fill="{c['blazer_dark']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
        <path d="M 412 374 C 446 374 454 416 426 438 L 386 416 Z" fill="{c['skin']}" stroke="{c['outline']}" stroke-width="3.4" stroke-linejoin="round"/>
      </g>
    </svg>"""


def institutional_firms(uid: str = "s") -> str:
    c = AVATAR_COLORS
    return f"""
    <svg viewBox="0 0 900 720" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
      <rect width="900" height="720" fill="#0E1014"/>
      <!-- Neutral non-avatar institutional bank/business facade -->
      <rect x="90" y="540" width="720" height="24" fill="#2A3240" stroke="{c['outline']}" stroke-width="3.5"/>
      <g id="{uid}-bldg">
        <rect x="175" y="180" width="550" height="360" fill="#1C232D" stroke="{c['outline']}" stroke-width="4"/>
        <polygon points="150,180 450,90 750,180" fill="#26303F" stroke="{c['outline']}" stroke-width="4"/>
        <rect x="225" y="210" width="46" height="330" fill="#2D3849" stroke="{c['outline']}" stroke-width="3.2"/>
        <rect x="335" y="210" width="46" height="330" fill="#2D3849" stroke="{c['outline']}" stroke-width="3.2"/>
        <rect x="519" y="210" width="46" height="330" fill="#2D3849" stroke="{c['outline']}" stroke-width="3.2"/>
        <rect x="629" y="210" width="46" height="330" fill="#2D3849" stroke="{c['outline']}" stroke-width="3.2"/>
        <rect x="412" y="370" width="76" height="170" fill="#60A5FA" fill-opacity="0.22" stroke="{c['outline']}" stroke-width="3.5"/>
      </g>
    </svg>"""


SCENE_REGISTRY = {
    "balcony_owner": balcony_owner,
    "desk_audit": desk_audit,
    "cashflow_storefront": cashflow_storefront,
    "topdown_invoices": topdown_invoices,
    "midnight_office": midnight_office,
    "sober_portrait": sober_portrait,
    "institutional_firms": institutional_firms,
}


def render_svg_scene(preset: str, uid: str = "sc") -> str:
    fn = SCENE_REGISTRY.get(preset, desk_audit)
    return fn(uid=uid)


def animate_svg_scene_js(preset: str, uid: str, dur: float) -> list[str]:
    """Return GSAP animation statements tailored to each scene's real SVG groups."""
    lines: list[str] = []
    cycles = max(1, int(round(dur / 4.0)))
    cycle_d = round(dur / cycles, 2)

    if preset == "balcony_owner":
        lines.append(f'tl.fromTo("#{uid}-avatar", {{ y: 0 }}, {{ y: -6, duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
        lines.append(f'tl.fromTo("#{uid}-tablet", {{ y: 0, rotation: 0 }}, {{ y: -5, rotation: 1.5, transformOrigin: "center", duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
        lines.append(f'tl.fromTo("#{uid}-aura", {{ scale: 0.94, opacity: 0.65 }}, {{ scale: 1.08, opacity: 1.0, transformOrigin: "center", duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
    elif preset == "desk_audit":
        lines.append(f'tl.fromTo("#{uid}-avatar", {{ y: 4 }}, {{ y: -4, duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
        lines.append(f'tl.fromTo("#{uid}-binder", {{ rotation: -2, y: 0 }}, {{ rotation: 2.5, y: -5, transformOrigin: "center", duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
    elif preset == "cashflow_storefront":
        lines.append(f'tl.fromTo("#{uid}-inflow", {{ x: -24, opacity: 0.45 }}, {{ x: 18, opacity: 1.0, duration: {cycle_d:.2f}, repeat: {cycles-1}, ease: "power1.inOut" }}, 0);')
        lines.append(f'tl.fromTo("#{uid}-outflow", {{ x: -16, y: -6, opacity: 0.5 }}, {{ x: 24, y: 6, opacity: 1.0, duration: {cycle_d:.2f}, repeat: {cycles-1}, ease: "power1.inOut" }}, 0.3);')
    elif preset == "topdown_invoices":
        lines.append(f'tl.fromTo("#{uid}-paper", {{ x: 0, y: 0 }}, {{ x: -10, y: 8, duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
        lines.append(f'tl.fromTo("#{uid}-hands", {{ y: 12 }}, {{ y: -6, duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
    elif preset == "midnight_office":
        lines.append(f'tl.fromTo("#{uid}-avatar", {{ y: 2, x: 0 }}, {{ y: -4, x: -4, duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
        lines.append(f'tl.fromTo("#{uid}-clock", {{ scale: 0.98 }}, {{ scale: 1.04, transformOrigin: "center", duration: {cycle_d/2:.2f}, yoyo: true, repeat: {cycles*2-1}, ease: "sine.inOut" }}, 0);')
    elif preset == "sober_portrait":
        lines.append(f'tl.fromTo("#{uid}-avatar", {{ scale: 0.99, y: 4 }}, {{ scale: 1.03, y: -3, transformOrigin: "center bottom", duration: {dur:.2f}, ease: "none" }}, 0);')
    elif preset == "institutional_firms":
        lines.append(f'tl.fromTo("#{uid}-bldg", {{ scale: 0.97, y: 6 }}, {{ scale: 1.03, y: -4, transformOrigin: "center bottom", duration: {dur:.2f}, ease: "none" }}, 0);')
    return lines
