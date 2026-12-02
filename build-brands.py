#!/usr/bin/env python3
"""Build standalone brand pages for the solar installers directory.

Reads the INSTALLERS data from index.html and the static installer cards
from cities/*.html, then writes brands/<slug>.html (one page per brand that
at least one installer lists), adds a "Browse by brand" section to index.html
and the brand URLs to sitemap.xml.

Matching rule: case-insensitive substring on the installer's `brands` field,
exactly like the index brand filter (data-brand values) — except `sma`,
which uses a word boundary so "smart" (SkyElectric) does not false-match.
Brands no installer lists (SolarMD, Deye, SunX) get no page.
"""
import html as H
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = "https://solar-installers-pakistan.vercel.app"

# ---------------------------------------------------------------- data
def parse_installers():
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    start = src.find("var INSTALLERS = [")
    end = src.find("\n    ];", start)
    body = src[start:end]
    objs, depth, cur, instr, esc = [], 0, "", False, False
    for ch in body:
        if instr:
            cur += ch
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                instr = False
            continue
        if ch == '"':
            instr = True
            cur += ch
        elif ch == "{":
            if depth == 0:
                cur = "{"
            else:
                cur += ch
            depth += 1
        elif ch == "}":
            depth -= 1
            cur += ch
            if depth == 0:
                objs.append(cur)
                cur = ""
        else:
            if depth > 0:
                cur += ch

    def field(o, key):
        m = re.search(r"\b" + key + r':"((?:[^"\\]|\\.)*)"', o)
        return json.loads('"' + m.group(1) + '"') if m else None

    def first_phone(o):
        m = re.search(r'phones:\[\{d:"(?:[^"\\]|\\.)*", t:"((?:[^"\\]|\\.)*)"', o)
        return json.loads('"' + m.group(1) + '"') if m else None

    out = []
    for o in objs:
        out.append({
            "name": field(o, "name"),
            "city": field(o, "city"),
            "brands": field(o, "brands"),
            "addr": field(o, "addr"),
            "phone": first_phone(o),
            "web": field(o, "web"),
        })
    return out


def parse_cards():
    """Static installer cards, copied verbatim from the city pages."""
    cards = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, "cities"))):
        if not fn.endswith(".html"):
            continue
        txt = open(os.path.join(ROOT, "cities", fn), encoding="utf-8").read()
        for m in re.finditer(r'<article class="card">.*?</article>', txt, re.S):
            card = m.group(0)
            nm = re.search(r"<h3>(.*?)</h3>", card)
            if nm:
                cards[H.unescape(nm.group(1))] = card
    return cards


# ------------------------------------------------------------- brands
# type: panel | inverter | battery | multi
# price: longi (brand-specific figures) | panel (Tier-1 range) | product (no brand price)
BRANDS = [
    # Solar panels
    ("LONGi", "longi", "panel", "longi",
     "LONGi is a Tier-1 panel brand. Alpha Solar\u2019s daily panel-price page lists Longi Hi-MO 7 panels, and five installers in this directory list LONGi on their own pages.", "longi"),
    ("Jinko", "jinko", "panel", "jinko",
     "Jinko is a Tier-1 panel brand \u2014 its Tiger Neo N-Type panels are listed by five installers in this directory.", "panel"),
    ("Canadian Solar", "canadian-solar", "panel", "canadian",
     "Canadian Solar is a Tier-1 panel brand. Zero Carbon is a certified Canadian Solar distributor, and five installers in this directory list it.", "panel"),
    ("JA Solar", "ja-solar", "panel", "ja solar",
     "JA Solar is a Tier-1 panel brand listed by four installers in this directory.", "panel"),
    ("Trina Solar", "trina-solar", "panel", "trina",
     "Trina Solar is a Tier-1 panel brand \u2014 Solar Citizen lists Trina N-type TOPCon panels. Two installers in this directory list it.", "panel"),
    ("Aiko", "aiko", "panel", "aiko",
     "Aiko panels are listed by Alpha Solar and Solar Works Pakistan.", "panel"),
    ("TCL", "tcl", "panel", "tcl",
     "TCL panels are listed by Alpha Solar.", "panel"),
    ("Astronergy", "astronergy", "panel", "astronergy",
     "Astronergy panels are listed by Nizam Energy \u2014 an Astronergy distributor \u2014 and by Royal Solar.", "panel"),
    ("Jolywood", "jolywood", "panel", "jolywood",
     "Jolywood panels are part of Inverex\u2019s own-brand panel range.", "panel"),
    ("Risen", "risen", "panel", "risen",
     "Risen panels are part of Inverex\u2019s own-brand panel range.", "panel"),
    ("Tongwei", "tongwei", "panel", "tongwei",
     "Tongwei panels are part of Inverex\u2019s own-brand panel range.", "panel"),
    ("Mustang", "mustang", "panel", "mustang",
     "Mustang 720W bifacial panels are listed by Inverex.", "panel"),
    ("Hyundai Solar", "hyundai-solar", "panel", "hyundai",
     "Zi Solar is an authorised Hyundai Solar distributor.", "panel"),
    ("ZNShine", "znshine", "panel", "znshine",
     "ZNShine panels are listed by Royal Solar.", "panel"),
    ("Yingli", "yingli", "panel", "yingli",
     "Yingli panels are listed by Royal Solar.", "panel"),
    ("Powerstone", "powerstone", "panel", "powerstone",
     "Powerstone panels are listed by Al Syed Solar Solutions in Peshawar.", "panel"),
    # Inverters
    ("Huawei", "huawei", "inverter", "huawei",
     "Huawei inverters are listed by four installers in this directory. EXPO Solar publishes a \u201cHuawei vs Growatt\u201d comparison, and Alpha Solar\u2019s panel page carries inverter tables including Huawei.", "product"),
    ("Growatt", "growatt", "inverter", "growatt",
     "Growatt inverters are listed by Alpha Solar and Abdul Rafay Solar Solutions. EXPO Solar publishes a \u201cHuawei vs Growatt\u201d comparison.", "product"),
    ("GoodWe", "goodwe", "inverter", "goodwe",
     "GoodWe inverters are listed by Alpha Solar and Solar Star Quetta, a GoodWe authorised dealer for 2026\u201327.", "product"),
    ("Solis", "solis", "inverter", "solis",
     "Solis inverters are listed by Alpha Solar and Solar Works Pakistan.", "product"),
    ("Sungrow", "sungrow", "inverter", "sungrow",
     "Sungrow inverters are listed by Grid Solar Installation and Solar Works Pakistan.", "product"),
    ("FoxESS", "foxess", "inverter", "foxess",
     "FoxESS inverters are listed by Alpha Solar.", "product"),
    ("Sofar", "sofar", "inverter", "sofar",
     "Sofar inverters are listed by Alpha Solar. Sofar also makes batteries.", "product"),
    ("SolarMax", "solarmax", "inverter", "solarmax",
     "SolarMax inverters are listed by Alpha Solar.", "product"),
    ("MaxPower", "maxpower", "inverter", "maxpower",
     "MaxPower inverters are listed by Alpha Solar.", "product"),
    ("Itel", "itel", "inverter", "itel",
     "Itel inverters are listed by Alpha Solar.", "product"),
    ("SMA", "sma", "inverter", "sma",
     "SMA inverters are listed by Zi Solar.", "product"),
    ("Voltrra", "voltrra", "inverter", "voltrra",
     "Voltrra inverters and batteries are listed by Solar Pakistan, its exclusive distributor for Islamabad, Rawalpindi and KP.", "product"),
    ("Royal Nexsun", "royal-nexsun", "inverter", "royal nexsun",
     "Royal Nexsun is Royal Solar\u2019s own-brand hybrid inverter line.", "product"),
    ("Hyvion", "hyvion", "inverter", "hyvion",
     "Hyvion is Royal Solar\u2019s own-brand hybrid inverter line.", "product"),
    # Panels, inverters & batteries
    ("Inverex", "inverex", "multi", "inverex",
     "Inverex is Pakistan\u2019s best-known home-grown solar brand \u2014 own-brand panels (Jolywood, Risen, Tongwei), Nitrox inverters and lithium batteries, sold through a nationwide dealer network. Inverex sells via dealers and has no installer directory of its own.", "panel"),
    # Batteries
    ("Pylontech", "pylontech", "battery", "pylontech",
     "Pylontech lithium batteries are listed by four installers in this directory.", "product"),
    ("Dyness", "dyness", "battery", "dyness",
     "Dyness lithium batteries are listed by Alpha Solar and Solar Works Pakistan.", "product"),
    ("Soluna", "soluna", "battery", "soluna",
     "Soluna batteries are listed by Alpha Solar and Solar Works Pakistan.", "product"),
    ("Pytes", "pytes", "battery", "pytes",
     "Pytes batteries are listed by Alpha Solar.", "product"),
    ("BYD", "byd", "battery", "byd",
     "BYD batteries are listed by Alpha Solar.", "product"),
    ("Narada", "narada", "battery", "narada",
     "Narada batteries are listed by Solar Works Pakistan.", "product"),
]

TYPE_LABEL = {
    "panel": "Solar panels",
    "inverter": "Inverters",
    "battery": "Lithium batteries",
    "multi": "Panels, inverters & batteries",
}
TYPE_GROUP = {
    "panel": "Solar panels",
    "inverter": "Inverters",
    "battery": "Batteries (LiFePO4)",
    "multi": "Panels, inverters & batteries",
}
CITY_SLUGS = {
    "Karachi": "karachi", "Lahore": "lahore", "Islamabad": "islamabad",
    "Rawalpindi": "rawalpindi", "Faisalabad": "faisalabad", "Multan": "multan",
    "Peshawar": "peshawar", "Quetta": "quetta",
}

# ------------------------------------------------------------- JSON-LD (P0-1, 26 Nov 2026)
# No prices in schema: the 3 published prices are stale (checked 9 Nov 2026)
# and were not re-verified in this run — schema carries name/phone/address/web
# only, all of which mirror the visible card content exactly.
def ld_json(obj):
    """Render a JSON-LD dict as a <script type=application/ld+json> block."""
    txt = json.dumps(obj, ensure_ascii=False, indent=2)
    assert "</script" not in txt.lower(), "JSON-LD contains </script>"
    return '<script type="application/ld+json">\n' + txt + '\n    </script>'


def installer_ld(it):
    """LocalBusiness for one installer — name/phone/address/web only where published."""
    lb = {"@type": "LocalBusiness", "name": it["name"]}
    if it.get("phone"):
        lb["telephone"] = it["phone"]
    if it.get("addr"):
        lb["address"] = it["addr"]
    if it.get("web"):
        lb["url"] = it["web"]
    return lb


def installer_itemlist(page_title, list_name, url, installers):
    """WebPage + ItemList of installers (LocalBusiness per installer)."""
    return {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": url, "url": url, "name": page_title,
             "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "ItemList", "name": list_name,
             "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "item": installer_ld(it)}
                 for i, it in enumerate(installers)
             ]},
        ],
    }

TIER1_NOTE = ("Tier-1 N-type panels cost roughly Rs 30\u201346 per watt depending on the "
    "source \u2014 three 2026 market guides give Rs 30\u201338, Rs 36\u201343 and Rs 39\u201346 per watt "
    "(dated 10 Nov 2026). Sources disagree on the exact figure, so treat any single number with caution.")

def match(installer, key):
    b = (installer["brands"] or "").lower()
    if key == "sma":
        return re.search(r"\bsma\b", b) is not None
    return key.lower() in b


def faq_items(brand, matched, cities, has_price):
    """FAQ Q&As for a brand page — answers use only verified site facts:
    installer counts from the matched data, the 3 price-publishers, the
    site's verification wording, and the ppib.gov.pk re-check advice.
    Nothing invented: no brand price, warranty figure or service claim."""
    name, slug, typ, key, intro, price = brand
    n = len(matched)
    city_list = ", ".join(cities)
    if has_price:
        price_a = ("Some do \u2014 see the \u201cPublished prices\u201d box on an installer\u2019s card "
            "above. No installer publishes a " + name + "-only price, so ask for a written "
            "quote with the " + name + " brand and wattage named.")
    else:
        price_a = ("No \u2014 no installer on this page publishes a price for " + name + " equipment. "
            "Only 3 of the 43 installers in this directory publish any prices at all "
            "(Alpha Solar, Beyond Green Solar and Solar Citizen), so ask for a written "
            "quote with the " + name + " brand and wattage named.")
    return [
        ("Do installers on this page publish prices for " + name + "?", price_a),
        ("How many verified installers list " + name + "?",
         str(n) + " installer" + ("s" if n != 1 else "") + " in " + str(len(cities)) +
         " " + ("city" if len(cities) == 1 else "cities") + ": " + city_list + ". Every listing "
         "was checked against a public source \u2014 the installer\u2019s own website, its "
         "official listing, or the PPIB/AEDB certified-installer lists \u2014 before it was published."),
        ("What does \u201cverified\u201d mean on this site?",
         "Every listing is checked against a public source before it is published \u2014 the "
         "company\u2019s own website, its official listing, or the PPIB/AEDB certified-installer "
         "lists. A field that could not be found in a public source says \u201cnot published\u201d "
         "instead of being guessed."),
        ("How do I compare quotes for " + name + "?",
         "Ask each installer for the quote in writing, with the " + name + " brand and wattage "
         "named, plus the inverter brand, battery chemistry and structure type \u2014 so you can "
         "compare like with like. Only 3 of the 43 installers in this directory publish prices; "
         "everyone else quotes after a site survey."),
        ("Is an installer on this page PPIB-certified?",
         "Check the certification line on each installer\u2019s card \u2014 it shows exactly what "
         "the sources state, including when a validity date has passed. A lapsed date does not "
         "prove a company lost certification, as firms renew \u2014 but always re-check the "
         "current list at ppib.gov.pk before paying an advance."),
    ]


def faq_page_ld(items):
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in items
        ],
    }


def faq_section_html(items):
    parts = ['      <section class="block" id="faq">\n        <h2>Frequently asked questions</h2>\n        <div class="panel faq">\n']
    for q, a in items:
        parts.append('          <h3>' + H.escape(q) + '</h3>\n')
        parts.append('          <p>' + H.escape(a) + '</p>\n')
    parts.append('        </div>\n      </section>\n')
    return "".join(parts)


def price_section(brand):
    name, slug, typ, key, intro, price = brand
    if price == "longi":
        return (
            '<section class="block" id="prices">\n'
            '        <h2>What LONGi panels cost per watt</h2>\n'
            '        <p class="sub">Brand-specific per-watt figures from three sources, all dated 10 Nov 2026. '
            'The spread itself is the honest figure \u2014 sources disagree.</p>\n'
            '        <div class="panel">\n'
            '          <table class="prices"><thead><tr><th>Source</th><th>Longi per watt</th></tr></thead><tbody>'
            '<tr><td>SolarCalculatorHub</td><td class="num">Rs 34\u201338/W</td></tr>'
            '<tr><td>SolarPakistanGuide</td><td class="num">Rs 40\u201348/W</td></tr>'
            '<tr><td>Alpha Solar, daily panel-price page (10 Nov 2026)</td><td class="num">Rs 45/W</td></tr>'
            '</tbody></table>\n'
            '          <p class="note">' + TIER1_NOTE + ' No installer in this directory publishes a '
            'Longi-only system price \u2014 ask for a written quote with the panel brand and wattage named.</p>\n'
            '        </div>\n'
            '      </section>\n'
        )
    if price == "panel":
        return (
            '<section class="block" id="prices">\n'
            '        <h2>What ' + H.escape(name) + ' panels cost \u2014 market range</h2>\n'
            '        <p class="sub">No brand-specific per-watt price for ' + H.escape(name) + ' is published '
            'separately in the research \u2014 the figure below is the Tier-1 range in general.</p>\n'
            '        <div class="panel">\n'
            '          <p class="note">' + TIER1_NOTE + '</p>\n'
            '          <p class="note">Always get the quote in writing with the panel brand and wattage named, '
            'so you can compare like with like.</p>\n'
            '        </div>\n'
            '      </section>\n'
        )
    # product (inverter / battery / multi handled as product except Inverex=panel)
    thing = "inverters" if typ in ("inverter", "multi") else "batteries"
    extra = ""
    if typ == "battery":
        extra = (" Lithium batteries in general add roughly Rs 45,000\u201370,000 per kWh, "
            "per market guides (Sep 2026).")
    return (
        '<section class="block" id="prices">\n'
        '        <h2>What ' + H.escape(name) + ' costs</h2>\n'
        '        <p class="sub">No brand-specific price for ' + H.escape(name) + '\u2019s ' + thing + ' is '
        'published in the research we used \u2014 ask for a written quote with the brand named.</p>\n'
        '        <div class="panel">\n'
        '          <p class="note">For context, ' + TIER1_NOTE + ' That range covers solar panels in '
        'general, not this brand\u2019s ' + thing + '.' + extra + '</p>\n'
        '        </div>\n'
        '      </section>\n'
    )


def brand_page(brand, matched, cards):
    name, slug, typ, key, intro, price = brand
    cities = sorted({i["city"] for i in matched})
    n = len(matched)
    type_label = TYPE_LABEL[typ]
    # P1-1 (2 Dec 2026): drop the 28-char " | Solar Installers Pakistan" suffix —
    # every brand title is then <=60. The multi label would still push Inverex
    # to 62, so the multi type gets no suffix at all (30 chars).
    if typ == "multi":
        title = f"{name} installers in Pakistan"
    else:
        title = f"{name} installers in Pakistan \u2014 {type_label}"
    assert len(title) <= 60, f"title too long ({len(title)}): {title}"
    # P1-2 (2 Dec 2026): promise "published prices" only when a card on this
    # page actually carries a pricebox; otherwise say "brands listed".
    has_price = any("pricebox" in cards[i["name"]] for i in matched)
    price_word = "published prices" if has_price else "brands listed"
    desc = (f"{n} verified installer{'s' if n != 1 else ''} in Pakistan list{'s' if n != 1 else ''} "
            f"{name} {type_label.lower()} \u2014 phone, WhatsApp and {price_word}. Updated 2 Dec 2026.")
    assert len(desc) <= 160, f"meta too long ({len(desc)}): {desc}"
    url = f"{BASE}/brands/{slug}.html"
    items = faq_items(brand, matched, cities, has_price)
    graph = installer_itemlist(title, f"Installers listing {name}", url, matched)
    graph["@graph"].append(faq_page_ld(items))
    ld = ld_json(graph)
    ld = "\n".join("    " + ln for ln in ld.split("\n"))

    lede = H.escape(intro)
    if slug == "ja-solar":
        lede += (" Note: Alpha Solar and Solar Works Pakistan list bare \u201cJA\u201d without the full name "
            "\u2014 they are not counted on this page, matching the directory\u2019s brand filter.")
    if slug == "foxess":
        lede += (" Note: Solar Pakistan is the official distribution partner for \u201cFOX ESS\u201d "
            "(spelled with a space) \u2014 that listing is not counted on this page, matching the "
            "directory\u2019s brand filter.")

    cards_html = "".join(cards[i["name"]] for i in matched)
    city_links = "".join(
        f'<a href="../cities/{CITY_SLUGS[c]}.html"><b>{c}</b><span>'
        f'{sum(1 for i in matched if i["city"] == c)} installer'
        f'{"s" if sum(1 for i in matched if i["city"] == c) != 1 else ""}</span></a>'
        for c in cities
    )
    more = ""
    for g in ("panel", "inverter", "battery", "multi"):
        group = [b for b in BRANDS if b[2] == g]
        links = "".join(
            f'<a href="{b[1]}.html"><b>{H.escape(b[0])}</b><span>{COUNTS[b[1]]} installer'
            f'{"s" if COUNTS[b[1]] != 1 else ""} \u00b7 {TYPE_LABEL[b[2]]}</span></a>'
            for b in group
        )
        more += (f'        <div class="panel">\n          <h3>{TYPE_GROUP[g]}</h3>\n'
                 f'          <div class="citylinks">{links}</div>\n        </div>\n')

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <meta name="color-scheme" content="light dark" />
    <link rel="icon" href="data:," />
    <title>{H.escape(title)}</title>
    <meta name="description" content="{H.escape(desc)}" />
    <link rel="canonical" href="{url}" />
    <meta property="og:title" content="{H.escape(title)}" />
    <meta property="og:description" content="{H.escape(desc)}" />
    <meta property="og:type" content="website" />
    <meta property="og:url" content="{url}" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Archivo:wght@400;500;600;700&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="../style.css" />
{ld}
  </head>
  <body>
    <div class="wrap">
      <nav class="site-nav" aria-label="Main navigation">
        <a class="brand" href="../index.html">Solar Installers <span class="sun">Pakistan</span></a>
        <div class="navlinks"><a href="../index.html">Directory</a><a href="../index.html#cities">Cities</a><a href="../index.html#brands">Brands</a><a href="../add-listing.html">Add a listing</a><a href="../about.html">About</a><a href="../contact.html">Contact</a><a href="../privacy-policy.html">Privacy</a></div>
      </nav>
      <header class="hero">
        <div class="hero-grid">
          <div>
            <h1>{H.escape(name)} installers in <span class="sun">Pakistan</span></h1>
            <p class="lede">{lede}</p>
            <div class="stats">
              <div class="stat"><b>{n}</b><span>verified installer{"s" if n != 1 else ""}</span></div>
              <div class="stat"><b>{H.escape(type_label)}</b><span>equipment type</span></div>
              <div class="stat"><b>{len(cities)}</b><span>cities covered</span></div>
              <div class="stat"><b>2 Dec 2026</b><span>page updated</span></div>
            </div>
          </div>
        </div>
      </header>

      <h2 style="margin-top:26px">Installers listing {H.escape(name)}</h2>
      <div class="grid">{cards_html}</div>

{price_section(brand)}
      <section class="block">
        <h2>Installers by city</h2>
        <p class="sub">The {H.escape(name)} installers in this directory, by city.</p>
        <div class="citylinks">{city_links}</div>
      </section>

      <section class="block">
        <h2>More brands</h2>
        <p class="sub">Every brand the installers in this directory actually list on their own pages.</p>
        <div class="brands">
{more}        </div>
      </section>

{faq_section_html(items)}      <footer>
        <nav class="footnav" aria-label="Footer">
          <a href="../index.html">Directory</a>
          <a href="../index.html#cities">Cities</a>
          <a href="../index.html#brands">Brands</a>
          <a href="../add-listing.html">Add a listing</a>
          <a href="../about.html">About</a>
          <a href="../contact.html">Contact</a>
          <a href="../privacy-policy.html">Privacy policy</a>
          <a href="../terms.html">Terms of service</a>
          <a href="../disclaimer.html">Disclaimer</a>
        </nav>
        <p>Free verified directory of solar installers in Pakistan. Listing data checked 9 Nov 2026; this page updated 2 Dec 2026. Every listing is verified from a public source before it is published \u2014 always confirm a quote in writing before paying.</p>
      </footer>
    </div>
  </body>
</html>
"""


if __name__ == "__main__":
    installers = parse_installers()
    cards = parse_cards()
    print(f"installers: {len(installers)}, cards extracted: {len(cards)}")
    assert len(installers) == 43, "expected 43 installers"
    assert len(cards) == 43, "expected 43 cards"

    global COUNTS
    COUNTS = {}
    matched_map = {}
    for b in BRANDS:
        name, slug, typ, key, intro, price = b
        matched = [i for i in installers if match(i, key)]
        matched_map[slug] = matched
        COUNTS[slug] = len(matched)
        assert len(matched) >= 1, f"brand {name} has no installers"
        missing = [i["name"] for i in matched if i["name"] not in cards]
        assert not missing, f"missing cards for {name}: {missing}"

    os.makedirs(os.path.join(ROOT, "brands"), exist_ok=True)
    for b in BRANDS:
        slug = b[1]
        path = os.path.join(ROOT, "brands", slug + ".html")
        open(path, "w", encoding="utf-8").write(brand_page(b, matched_map[slug], cards))
        print(f"  {slug}.html: {COUNTS[slug]} installers")

    # coverage check: every installer with a brands string appears on >=1 brand page
    covered = set()
    for slug, m in matched_map.items():
        covered.update(i["name"] for i in m)
    with_brands = {i["name"] for i in installers if i["brands"]}
    print("installers with brands data:", len(with_brands),
          "| covered by brand pages:", len(with_brands & covered),
          "| uncovered:", sorted(with_brands - covered))

    # ---- index.html: Browse by brand section + nav/footer links
    idx_path = os.path.join(ROOT, "index.html")
    idx = open(idx_path, encoding="utf-8").read()
    assert "Browse by brand" not in idx, "section already present"
    groups = ""
    for g in ("panel", "inverter", "battery", "multi"):
        group = [b for b in BRANDS if b[2] == g]
        links = "".join(
            f'<a href="brands/{b[1]}.html"><b>{H.escape(b[0])}</b><span>{COUNTS[b[1]]} installer'
            f'{"s" if COUNTS[b[1]] != 1 else ""}</span></a>'
            for b in group
        )
        groups += (f'          <div class="panel">\n            <h3>{TYPE_GROUP[g]}</h3>\n'
                   f'            <div class="citylinks">{links}</div>\n          </div>\n')
    section = (
        '\n      <!-- BROWSE BY BRAND -->\n'
        '      <section class="block" id="browse-brands">\n'
        '        <h2>Browse by brand</h2>\n'
        '        <p class="sub">One page per brand the installers in this directory actually list \u2014 '
        'with per-watt prices where published and the installers who carry it, city by city.</p>\n'
        '        <div class="brands">\n' + groups + '        </div>\n'
        '      </section>\n'
    )
    anchor = "      <!-- BEFORE YOU SIGN -->"
    assert anchor in idx
    idx = idx.replace(anchor, section + "\n" + anchor, 1)
    idx = idx.replace(
        '<a href="#cities">Cities</a><a href="add-listing.html">',
        '<a href="#cities">Cities</a><a href="#brands">Brands</a><a href="add-listing.html">', 1)
    idx = idx.replace(
        '<a href="#cities">Cities</a>\n          <a href="add-listing.html">',
        '<a href="#cities">Cities</a>\n          <a href="#brands">Brands</a>\n          <a href="add-listing.html">', 1)
    open(idx_path, "w", encoding="utf-8").write(idx)
    print("index.html updated")

    # ---- sitemap.xml: add brand URLs (26 Nov 2026: NO lastmod, monthly/0.6)
    sm_path = os.path.join(ROOT, "sitemap.xml")
    sm = open(sm_path, encoding="utf-8").read()
    entries = ""
    for b in BRANDS:
        loc = f"{BASE}/brands/{b[1]}.html"
        if loc in sm:
            continue
        entries += (
            "  <url>\n"
            f"    <loc>{loc}</loc>\n"
            "    <changefreq>monthly</changefreq>\n"
            "    <priority>0.6</priority>\n"
            "  </url>\n"
        )
    if entries:
        sm = sm.replace("</urlset>", entries + "</urlset>", 1)
        open(sm_path, "w", encoding="utf-8").write(sm)
    print(f"sitemap updated: {sm.count('<loc>')} locs total")
    print("DONE")
