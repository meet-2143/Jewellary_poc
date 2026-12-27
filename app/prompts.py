"""Layered prompt builder.

Final prompt = fidelity rules + jewellery type + segment + scene (+ lighting/composition)
             + occasion + typography + contact footer + user tweak.
Every layer is a plain dict/string so marketing can tune prompts without touching code.
"""


def fidelity_rules(n_products: int) -> str:
    if n_products <= 1:
        subject = "The attached photo is the REAL jewellery product."
    else:
        subject = (
            f"The {n_products} attached photos each show a different REAL jewellery product. "
            f"Show all {n_products} together in the same scene, each one fully visible, "
            "none cropped and none overlapping another."
        )
    return (
        f"{subject} Treat each as a fixed reference. "
        "Do NOT change the design, shape, proportions, number or placement of gemstones, "
        "engravings, enamel colours, filigree or chain pattern. Keep the metal colour exactly the same "
        "(yellow / rose / white gold, silver, oxidised) and keep every gemstone colour exact. "
        "Only change the surroundings, lighting, surface and styling. "
        "Discard everything else in the photos: old backgrounds, mannequins, busts, stands, "
        "logos, banners and text. "
        "Render physically correct reflections, soft contact shadows and sharp macro detail. "
        "No extra jewellery pieces and no watermarks."
    )


JEWELLERY_TYPES = {
    "auto": "",
    "multiple_pieces": "The photos are different pieces (for example a necklace and a bracelet). Lay out every piece so its full design is visible.",
    "ring": "The product is a ring. Show it upright or at a 3/4 angle so the stone and band are both visible.",
    "necklace": "The product is a necklace. Drape it naturally over the scene props so its curve and full drop are visible. Do not use a mannequin or bust.",
    "earrings": "The product is a pair of earrings. Show both earrings symmetrically, hanging or resting on the props.",
    "bangles": "The product is a set of bangles. Stack or arrange them so every bangle's pattern is visible.",
    "bracelet": "The product is a bracelet. Lay it in a natural curve so the full link pattern and clasp are visible.",
    "pendant": "The product is a pendant. Show it upright and facing the camera so the whole face of the pendant and its bail are visible.",
    "maang_tikka": "The product is a maang tikka (forehead jewellery). Show it laid flat or on a model's parting.",
    "watch": "The product is a watch. Keep the dial, hands and strap exactly as in the photo.",
}

# Segment = who the user is. It decides the overall creative direction.
SEGMENTS = {
    "retail_jeweller": {
        "label": "Retail jeweller (showroom)",
        "direction": "Premium heritage jewellery campaign. Rich, aspirational, trustworthy.",
    },
    "devotional": {
        "label": "Devotional / deity jewellery",
        "direction": "Reverent, auspicious and dignified. Symmetrical, warm and glowing, rich gold tones, no playfulness.",
    },
    "instagram_seller": {
        "label": "Instagram / home seller",
        "direction": "Trendy, scroll-stopping social media aesthetic. Vibrant, modern, shot looks like a creator's feed.",
    },
    "marketplace_seller": {
        "label": "Marketplace seller (Amazon/Flipkart/Meesho)",
        "direction": "Clean e-commerce listing image. Product centred, fills 80% of the frame, minimal distraction.",
    },
    "bridal": {
        "label": "Bridal / wedding",
        "direction": "Opulent Indian wedding mood. Royal, ceremonial, warm golden light, rich textures.",
    },
    "fashion_jewellery": {
        "label": "Imitation / fashion jewellery",
        "direction": "Fun, colourful, youthful styling for everyday and party wear.",
    },
    "luxury": {
        "label": "Luxury / diamond",
        "direction": "Minimal, dark, cinematic, high-end editorial. Dramatic lighting, lots of negative space.",
    },
}

# Style = the scene / backdrop. Independent of segment.
STYLES = {
    "royal_heritage_silk": (
        "Dark chocolate-brown Banarasi silk saree with a gold zari brocade border, flowing in soft folds. "
        "A small cluster of fresh white jasmine blossoms to one side. The jewellery lies across the fabric on a diagonal."
    ),
    "navy_velvet_display": (
        "Deep navy-blue velvet display rolls and blocks with soft folds. Behind them, out of focus, an ornate "
        "golden lattice lantern and small white baby's-breath flowers. Rich, moody blue and gold palette."
    ),
    "dark_wood_devotional": (
        "A dark polished walnut wood-grain panel with natural visible grain, a soft central spotlight "
        "and darker vignette edges."
    ),
    "chess_concept": (
        "A pastel powder-blue and ivory-white checkered chessboard with matte pastel-blue and ivory chess pieces "
        "(a king, pawns and a knight) arranged mid-game. A playful, conceptual 'power move' story."
    ),
    "carved_wood_chest": (
        "The jewellery drapes over the lid and front of an antique hand-carved rosewood treasure chest. "
        "Pink lotus petals and a small brass bowl of jasmine beside it, deep dark-brown backdrop."
    ),
    "dark_walnut_table": (
        "A round polished dark walnut tabletop with an embroidered deep-brown fabric behind it. "
        "The jewellery curves across the wood on a diagonal, close-up, very shallow depth of field."
    ),
    "temple_stone": (
        "Weathered carved temple stone with a lit brass diya and a few marigold flowers, deep warm shadows."
    ),
    "emerald_velvet_editorial": (
        "Folds of deep emerald-green velvet and an antique brass tray, a single ivory flower, moody dark backdrop."
    ),
    "white_packshot": "Pure white seamless background, soft even studio lighting, subtle natural shadow beneath the product.",
    "marble_luxury": "Polished white-and-gold veined marble surface, soft window light, shallow depth of field.",
    "velvet_display": "Deep royal-blue or maroon velvet display with a soft spotlight and gentle glow.",
    "dark_cinematic": "Black reflective acrylic surface, dramatic rim light, sparkles and soft bokeh highlights.",
    "lifestyle_flatlay": "Lifestyle flat-lay on linen with dried flowers and a silk ribbon, natural daylight.",
    "model_shot": "Worn by an elegant Indian model in a professional editorial portrait, jewellery in sharp focus.",
    "floating_macro": "Product floating mid-air with a soft gradient background, macro lens, crisp facets and glints.",
}

# Styles that need different lighting / composition than the dark-editorial default.
STYLE_DIRECTION = {
    "dark_wood_devotional": {
        "composition": (
            "Symmetrical, centred composition: the piece stands upright in the exact centre facing the camera, "
            "filling about half the frame height. Keep generous calm space above it for a logo and below it for text."
        ),
    },
    "chess_concept": {
        "lighting": (
            "Bright, soft natural daylight from one side at an angle, crisp long soft shadows from the chess pieces, "
            "airy pastel colours with real material texture."
        ),
        "composition": (
            "Overhead top-down flat-lay shot at a slight diagonal. The jewellery pieces lie directly on the board "
            "squares, large and fully visible. One or two elegant manicured hands (anatomically correct, five fingers "
            "each, red nail polish) enter from the frame edges moving a chess piece. Keep the lower quarter calmer for text."
        ),
    },
    "navy_velvet_display": {
        "composition": (
            "Portrait composition. The jewellery drapes over the front face and edge of the rounded velvet blocks, "
            "large and close. Keep the top fifth calm and uncluttered."
        ),
    },
}

# Occasion = optional festival/event layer.
OCCASIONS = {
    "none": "",
    "diwali": "Diwali theme: glowing diyas, warm golden bokeh lights, marigold petals, festive warm tones.",
    "dhanteras": "Dhanteras theme: brass kalash, gold coins, lakshmi motifs, auspicious red and gold palette.",
    "akshaya_tritiya": "Akshaya Tritiya theme: golden kalash, gold coins, mango leaves, auspicious saffron and gold tones.",
    "navratri": "Navratri theme: vibrant garba colours, dandiya sticks, mirror-work fabric, energetic festive mood.",
    "karwa_chauth": "Karwa Chauth theme: decorated pooja thali, mehendi hands, red and gold dupatta, romantic evening glow.",
    "raksha_bandhan": "Raksha Bandhan theme: rakhi thread, sweets and a pooja thali, affectionate festive mood.",
    "eid": "Eid theme: crescent moon, lanterns, soft emerald and gold tones, elegant mood.",
    "wedding_season": "Wedding season theme: red and gold bridal setting, flowers, mandap-inspired backdrop.",
    "valentines": "Valentine's theme: soft red roses, blush pink tones, romantic soft light.",
    "christmas": "Christmas theme: warm fairy lights, pine and red ribbon, cosy winter glow.",
}

# How the headline is lettered.
HEADLINE_STYLES = {
    "elegant_serif": (
        'The headline "{text}" in a large, thin, elegant ivory serif, bottom-left, placed over a calm dark area.'
    ),
    "bold_gold_display": (
        'The headline "{text}" in very large, bold, glossy metallic-gold display lettering with a soft warm '
        "gradient and subtle bevel, centred in the lower third, with a small gold ornamental flourish on each side."
    ),
    "script_tagline": (
        'The headline "{text}" in elegant flowing italic calligraphic script, mixed with small light sans-serif '
        "connecting words, soft white with a gentle glow, bottom-left."
    ),
}

# One-click starting points. The UI applies these to the form.
PRESETS = {
    "heritage_editorial": {
        "label": "Heritage editorial (silk, serif headline)",
        "segment": "retail_jeweller", "style": "royal_heritage_silk", "aspect_ratio": "4:5",
        "headline_style": "elegant_serif", "jewellery_type": "necklace",
    },
    "velvet_showcase": {
        "label": "Velvet showcase (logo on top, product only)",
        "segment": "retail_jeweller", "style": "navy_velvet_display", "aspect_ratio": "9:16",
        "headline_style": "elegant_serif", "jewellery_type": "necklace",
    },
    "devotional_pendant": {
        "label": "Devotional pendant (centred, regional headline, contact footer)",
        "segment": "devotional", "style": "dark_wood_devotional", "aspect_ratio": "9:16",
        "headline_style": "bold_gold_display", "jewellery_type": "pendant",
    },
    "exhibition_concept": {
        "label": "Exhibition / concept story (chess, tagline, event details)",
        "segment": "retail_jeweller", "style": "chess_concept", "aspect_ratio": "9:16",
        "headline_style": "script_tagline", "jewellery_type": "multiple_pieces",
    },
}

ASPECT_RATIOS = ["4:5", "9:16", "1:1", "16:9", "3:4"]

# Names used to tell the model which areas to leave empty for elements added afterwards.
POSITION_NAMES = {
    "top_left": "top-left corner", "top_center": "top centre", "top_right": "top-right corner",
    "center": "centre", "bottom_left": "bottom-left corner", "bottom_center": "bottom centre",
    "bottom_right": "bottom-right corner",
}

DEFAULT_LIGHTING = (
    "One warm, low, directional key light from the side with soft falloff into deep shadow, "
    "golden highlights on the metal, rich tonal contrast, shallow depth of field, real material texture."
)
DEFAULT_COMPOSITION = (
    "Off-centre, layered composition where the jewellery is large and is the clear hero, "
    "filling about two thirds of the frame width."
)
ART_DIRECTION = (
    "Art direction: a magazine-quality luxury campaign photograph shot on a full-frame camera with a 100mm macro lens. "
    "{lighting} {composition} "
    "Full-bleed image with no border, frame or margin around the photograph. "
    "Never a plain white or flat studio background, never a catalogue cut-out look."
)

TEXT_RULES = (
    "All text must be crisp, perfectly legible, spelled exactly as supplied and drawn exactly once. "
    "For non-Latin scripts (Gujarati, Hindi, Marathi and others) reproduce every character exactly, with correct "
    "conjuncts and vowel signs. Add no other text, numbers or logos."
)


def _lines(value: str) -> list[str]:
    return [ln.strip() for ln in value.splitlines() if ln.strip()]


def build_prompt(
    *,
    segment: str,
    style: str,
    jewellery_type: str = "auto",
    occasion: str = "none",
    shop_name: str = "",
    headline: str = "",
    headline_style: str = "elegant_serif",
    offer_text: str = "",
    event_details: str = "",
    phone: str = "",
    instagram: str = "",
    facebook: str = "",
    address: str = "",
    extra: str = "",
    regional_text: str = "",
    regional_position: str = "bottom_center",
    n_products: int = 1,
    logo_position: str = "",
    overlay_positions: tuple | list = (),
) -> str:
    seg = SEGMENTS[segment]
    direction = STYLE_DIRECTION.get(style, {})
    parts = [
        "Create a professional, studio-quality jewellery advertising creative.",
        fidelity_rules(n_products),
        JEWELLERY_TYPES.get(jewellery_type, ""),
        f"Creative direction: {seg['direction']}",
        f"Scene: {STYLES[style]}",
        # The marketplace packshot is the one style that must stay plain.
        "" if style == "white_packshot" else ART_DIRECTION.format(
            lighting=direction.get("lighting", DEFAULT_LIGHTING),
            composition=direction.get("composition", DEFAULT_COMPOSITION),
        ),
        OCCASIONS.get(occasion, ""),
    ]

    # Areas the server fills afterwards (real logo, badge images, regional-language text).
    reserved = []
    if logo_position:
        reserved.append(f"the {POSITION_NAMES[logo_position]} (the brand logo goes here)")
    for pos in overlay_positions:
        reserved.append(f"the {POSITION_NAMES[pos]} (a badge image goes here)")
    if regional_text.strip():
        reserved.append(f"a wide band at the {POSITION_NAMES[regional_position]} (a regional-language headline goes here)")
    if reserved:
        parts.append(
            "Keep these areas calm, quiet and uncluttered, with nothing important in them: "
            + "; ".join(reserved) + ". Do NOT draw any logo, text, badge, frame or ornament in them. "
            "They are added afterwards."
        )

    text = []
    if shop_name and not logo_position:  # a real logo replaces the typed brand name
        text.append(f'The brand name "{shop_name}" centred at the top in refined metallic-gold serif capitals.')
    if headline:
        text.append(HEADLINE_STYLES[headline_style].replace("{text}", headline))
    if offer_text:
        text.append(f'The line "{offer_text}" in small light lettering near the bottom.')
    info = _lines(event_details)
    if info:
        text.append(
            "A compact information block, bottom-right, in small clean ivory sans-serif with thin divider lines, "
            "containing exactly these lines in this order, the first line largest:\n"
            + "\n".join(f'  {i}. "{ln}"' for i, ln in enumerate(info, 1))
        )

    contact = []
    if phone:
        contact.append(f'a phone icon followed by "{phone}"')
    if instagram:
        contact.append(f'an Instagram icon followed by "{instagram}"')
    if facebook:
        contact.append(f'a Facebook icon followed by "{facebook}"')
    if address or contact:
        footer = "A slim dark semi-transparent footer strip across the very bottom edge containing "
        bits = []
        if address:
            bits.append(f'the address "{address}" in small uppercase light lettering on the first line')
        if contact:
            bits.append("then one evenly spaced row with " + ", ".join(contact))
        text.append(footer + " ".join(bits) + ".")

    if text:
        parts.append(
            "Typography: add the following. " + " ".join(text)
            + " Integrate the lettering into the photograph with generous margins, never covering the jewellery. "
            + TEXT_RULES
        )
    else:
        parts.append("Do not add any text or logo.")

    if extra.strip():
        parts.append(f"Additional request from the user: {extra.strip()}")
    return "\n".join(p for p in parts if p)
