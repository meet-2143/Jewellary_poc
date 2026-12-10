"""Layered prompt builder.

Final prompt = base rules + jewellery type + segment + style + occasion + overlay text + user tweak.
Each layer is a plain dict so product/marketing can tune prompts without touching code.
"""

FIDELITY_RULES = (
    "The attached photo is the REAL jewellery product. Treat it as a fixed reference. "
    "Do NOT change the design, shape, proportions, number or placement of gemstones, "
    "engravings, filigree or chain pattern. Keep the metal colour exactly the same "
    "(yellow / rose / white gold, silver, oxidised) and keep every gemstone colour exact. "
    "Only change the surroundings, lighting, surface and styling. "
    "Discard everything else in the photo: its old background, mannequin, bust, stand, "
    "logos, banners and text. "
    "Render physically correct reflections, soft contact shadows and sharp macro detail. "
    "No extra jewellery pieces, no text artefacts, no watermarks."
)

JEWELLERY_TYPES = {
    "auto": "",
    "ring": "The product is a ring. Show it upright or at a 3/4 angle so the stone and band are both visible.",
    "necklace": "The product is a necklace. Drape it naturally over the scene props so its curve and full drop are visible. Do not use a mannequin or bust.",
    "earrings": "The product is a pair of earrings. Show both earrings symmetrically, hanging or on a stand.",
    "bangles": "The product is a set of bangles. Stack or arrange them so every bangle's pattern is visible.",
    "pendant": "The product is a pendant with chain. Hang it so the pendant faces the camera.",
    "maang_tikka": "The product is a maang tikka (forehead jewellery). Show it laid flat or on a model's parting.",
    "watch": "The product is a watch. Keep the dial, hands and strap exactly as in the photo.",
}

# Segment = who the user is. It decides the overall creative direction.
SEGMENTS = {
    "retail_jeweller": {
        "label": "Retail jeweller (showroom)",
        "direction": "Premium heritage jewellery campaign. Rich, aspirational, trustworthy.",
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

ASPECT_RATIOS = ["4:5", "1:1", "9:16", "16:9", "3:4"]

ART_DIRECTION = (
    "Art direction: a magazine-quality luxury campaign photograph, shot on a full-frame camera "
    "with a 100mm macro lens. One warm, low, directional key light from the side with soft falloff "
    "into deep shadow, golden highlights on the metal, rich tonal contrast, shallow depth of field, "
    "real material texture. Off-centre, layered composition where the jewellery is large and is the "
    "clear hero, filling about two thirds of the frame width. "
    "Full-bleed image with no border, frame or margin around the photograph. Never a plain white or flat studio background, never a catalogue cut-out look."
)


def build_prompt(
    *,
    segment: str,
    style: str,
    jewellery_type: str = "auto",
    occasion: str = "none",
    shop_name: str = "",
    headline: str = "",
    offer_text: str = "",
    extra: str = "",
) -> str:
    seg = SEGMENTS[segment]
    parts = [
        "Create a professional, studio-quality jewellery advertising photograph.",
        FIDELITY_RULES,
        JEWELLERY_TYPES.get(jewellery_type, ""),
        f"Creative direction: {seg['direction']}",
        f"Scene: {STYLES[style]}",
        # The marketplace packshot is the one style that must stay plain.
        "" if style == "white_packshot" else ART_DIRECTION,
        OCCASIONS.get(occasion, ""),
    ]
    overlay = []
    if shop_name:
        overlay.append(f'the brand name "{shop_name}" centred at the top in refined metallic-gold serif capitals')
    if headline:
        overlay.append(f'the headline "{headline}" near the bottom in a large, thin, elegant ivory serif')
    if offer_text:
        overlay.append(f'the line "{offer_text}" small at the very bottom in light ivory lettering')
    if overlay:
        parts.append(
            "Typography: add " + "; and ".join(overlay) + ". Integrate the lettering directly into "
            "the photograph with generous margins, no boxes, pills or banners, never covering the "
            "jewellery. Spell the text exactly as given and add no other text."
        )
    else:
        parts.append("Do not add any text or logo.")
    if extra.strip():
        parts.append(f"Additional request from the user: {extra.strip()}")
    return "\n".join(p for p in parts if p)
