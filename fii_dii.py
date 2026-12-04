def fetch_fii_dii():
    """Return verified institutional flows only.

    NSE's public reports page is a rendered web page, not a stable data API.
    Do not scrape arbitrary numbers from its HTML and mislabel them as flows.
    None means unavailable; strategy scoring treats unavailable data as neutral.
    """
    return None, None, "unavailable (not verified)"


def market_flow_score(fii, dii):
    score = 0
    notes = []
    for label, value in (("FII", fii), ("DII", dii)):
        if value is None:
            notes.append(f"{label} flow unavailable")
        elif value > 0:
            score += 5
            notes.append(f"{label} net buying")
        elif value < 0:
            score -= 5
            notes.append(f"{label} net selling")
    return score, notes
