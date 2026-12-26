"""The three tools the agent uses: search, outfit suggestion, and caption."""

import re
import config
from generate import generate
from utils.data_loader import load_listings


# ── Tool 1: search_listings ───────────────────────────────────────────────────

def search_listings(
    description: str,
    size: str | None = None,
    max_price: float | None = None,
) -> list[dict]:
    """
    Search the listings by keyword, with an optional size and price limit.

    Args:
        description: what the user wants, such as "vintage graphic tee".
        size:        a size to filter by, or None. Matches whole sizes only, so
                     "M" matches "S/M" but not "XL (oversized)".
        max_price:   highest price allowed, inclusive, or None.

    Returns:
        Matching listing dicts, best match first, up to
        config.SEARCH_RESULT_LIMIT. An empty list when nothing matches.
    """
    # Step 1: Load every listing with load_listings().
    listings = load_listings()

    # Step 2: Filter by max_price, when provided.
    if max_price is not None:
        listings = [l for l in listings if l["price"] <= max_price]

    # Whole-token match, so "M" matches "S/M" but not "XL (oversized)".
    if size is not None:
        target = size.strip().upper()
        matched = []
        for listing in listings:
            tokens = re.split(r"[\s/()]+", listing["size"].upper())
            tokens = [t for t in tokens if t]
            if target in tokens:
                matched.append(listing)
        listings = matched

    # Step 3: Score what's left by keyword overlap with `description`.
    desc_words = {w.rstrip("s") for w in re.findall(r"\w+", description.lower())}

    scored = []
    for listing in listings:
        haystack = " ".join([
            listing["title"],
            listing["description"],
            " ".join(listing["style_tags"]),
        ]).lower()
        haystack_words = {w.rstrip("s") for w in re.findall(r"\w+", haystack)}
        score = len(desc_words & haystack_words)

        # Step 4: Drop anything scoring zero.
        if score > 0:
            scored.append((score, listing))

    # Step 5: Sort by score, highest first, and return the listing dicts,
    # at most config.SEARCH_RESULT_LIMIT of them.
    scored.sort(key=lambda pair: pair[0], reverse=True)
    results = [listing for _, listing in scored]
    return results[: config.SEARCH_RESULT_LIMIT]


# ── Tool 2: suggest_outfit ────────────────────────────────────────────────────

def suggest_outfit(new_item: dict, wardrobe: dict) -> str:
    """
    Suggest one or two outfits for a thrifted item.

    Args:
        new_item: a listing dict.
        wardrobe: a dict with an 'items' list, which may be empty.

    Returns:
        Outfit ideas using the user's own clothes, or general styling advice when
        the wardrobe is empty.
    """
    items = wardrobe.get("items") or []

    item_description = (
        f"{new_item['title']} ({new_item['category']}, "
        f"{', '.join(new_item['colors'])}, "
        f"style: {', '.join(new_item['style_tags'])})"
    )

    # Step 1 + 2: empty wardrobe, general advice.
    if not items:
        prompt = (
            f"Someone is considering buying this thrifted item:\n"
            f"{item_description}\n\n"
            f"They don't have any wardrobe items saved yet. Give them one or "
            f"two general outfit ideas for how to style this piece, using "
            f"common wardrobe basics a person might already own. Keep it to "
            f"2-3 sentences."
        )
    # Step 3: real wardrobe, specific combinations.
    else:
        wardrobe_lines = "\n".join(
            f"- {it['name']} ({it['category']}, {', '.join(it['colors'])}, "
            f"style: {', '.join(it['style_tags'])})"
            for it in items
        )
        prompt = (
            f"Someone is considering buying this thrifted item:\n"
            f"{item_description}\n\n"
            f"Here is their current wardrobe:\n{wardrobe_lines}\n\n"
            f"Suggest one or two outfits that pair the new item with pieces "
            f"they already own. Name the specific pieces from their wardrobe. "
            f"Keep it to 2-3 sentences."
        )

    # Step 4: call the model and return its response.
    return generate(prompt)


# ── Tool 3: create_fit_card ───────────────────────────────────────────────────

def create_fit_card(outfit: str, new_item: dict) -> str:
    """
    Write a short caption for the find, mentioning its price and platform.

    Args:
        outfit:   the suggestion from suggest_outfit().
        new_item: the listing dict for the item.

    Returns:
        A two to four sentence caption, or a simple fallback message when
        `outfit` is empty.
    """
    # Step 1: guard against empty or whitespace-only outfit.
    if not outfit or not outfit.strip():
        return (
            f"{new_item['title']} — ${new_item['price']:.2f} on "
            f"{new_item['platform']}. No outfit details available yet."
        )

    # Step 2: build the prompt.
    brand_part = f"by {new_item['brand']} " if new_item.get("brand") else ""
    prompt = (
        f"Write a short, casual social-media caption (2-4 sentences) for a "
        f"thrifted fashion find someone is posting about. Write it like a "
        f"real person posting, not a product listing.\n\n"
        f"Item: {new_item['title']} {brand_part}"
        f"({new_item['condition']} condition, {', '.join(new_item['colors'])})\n"
        f"Price: ${new_item['price']:.2f}\n"
        f"Platform: {new_item['platform']}\n"
        f"Outfit idea: {outfit}\n\n"
        f"Mention the price and the platform naturally, once each. Capture "
        f"the vibe of the piece specifically, don't write something generic "
        f"enough to apply to any item."
    )

    # Step 3: call the model and return its response.
    return generate(prompt)
