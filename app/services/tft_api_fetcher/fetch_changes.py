from datetime import date, timedelta

from app.utils.consts import CHANGES_DAYS, MIN_SHARED_COMPS, TIER_ORDER


def fetch_changes(comps: dict[str, dict], history: list[dict], today: date) -> dict:
    """Compare the compositions with the ones from `CHANGES_DAYS` days ago.

    Args:
    ----
        comps: The current `best_pairs`.
        history: The files of `data/history`. Each one has the data as it was until its `date`,
            so the oldest one inside the period is how the period started. If there is none,
            nothing changed.
        today: The date of the current data.

    Returns:
    -------
        The compositions that went `up` or `down` a tier and the `new` ones, best tier first.

    """
    start = (today - timedelta(days=CHANGES_DAYS)).isoformat()
    period = sorted(
        (old for old in history if old["date"] >= start and is_same_set(comps, old["best_pairs"])),
        key=lambda old: old["date"],
    )
    # Files keyed by planner code may lack compositions, so they can't tell which ones are new
    complete = [old for old in period if is_keyed_by_name(old["best_pairs"])]
    old_tiers = tiers_by_name(period[0]["best_pairs"]) if period else {}
    old_names = set(complete[0]["best_pairs"]) if complete else set(comps)

    changes: dict[str, list[dict]] = {"up": [], "down": [], "new": []}
    best_first = sorted(comps, key=lambda name: (-TIER_ORDER[comps[name]["tier"]], name))
    for name in best_first:
        tier, old_tier = comps[name]["tier"], old_tiers.get(name)
        if name not in old_names:
            changes["new"].append({"name": name, "tier": tier})
        elif old_tier is not None and old_tier != tier:
            direction = "up" if TIER_ORDER[tier] > TIER_ORDER[old_tier] else "down"
            changes[direction].append({"name": name, "tier": tier, "old_tier": old_tier})
    return {"days": CHANGES_DAYS, **changes}


def is_same_set(comps: dict[str, dict], old_comps: dict[str, dict]) -> bool:
    """Tell if both belong to the same TFT set: a new one replaces nearly every composition."""
    shared = set(tiers_by_name(comps)) & set(tiers_by_name(old_comps))
    return len(shared) >= MIN_SHARED_COMPS * min(len(comps), len(old_comps))


def is_keyed_by_name(comps: dict[str, dict]) -> bool:
    """Tell if it has the current format, which never loses compositions."""
    return all(key == comp["name"] for key, comp in comps.items())


def tiers_by_name(comps: dict[str, dict]) -> dict[str, str]:
    """Get the tier of each composition, whatever the format of the data."""
    return {comp["name"]: comp["tier"] for comp in comps.values()}
