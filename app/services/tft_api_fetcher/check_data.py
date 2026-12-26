from app.utils.consts import MIN_COMPLETE_COMPS, MIN_COMPS, MIN_IMAGES

PLANNER_CODE_CHAMPIONS = 10


def find_problems(data: dict) -> list[str]:
    """Look for signs that the data was not read properly, so it must not be published.

    Args:
    ----
        data: The content of `data/current.json`.

    Returns:
    -------
        The problems found, empty if the data looks right.

    """
    comps = list(data["best_pairs"].values())
    if len(comps) < MIN_COMPS:
        return [f"Only {len(comps)} compositions, expected at least {MIN_COMPS}"]

    champions = [champion for comp in comps for champion in comp["champions"]]
    champion_names = {champion["name"] for champion in champions}
    item_names = {item["name"] for champion in champions for item in champion["items"]}
    carries = [any(champion["is_carry"] for champion in comp["champions"]) for comp in comps]

    checks: list[tuple[str, float, float]] = [
        ("compositions with champions", share(comp["champions"] for comp in comps), 1),
        ("compositions with a carry", share(carries), MIN_COMPLETE_COMPS),
        ("compositions with pairs", share(comp["pairs"] for comp in comps), MIN_COMPLETE_COMPS),
        (
            "champions with image",
            share(data["champion_weapon_images"].get(name) for name in champion_names),
            MIN_IMAGES,
        ),
        (
            "items with image",
            share(data["item_images"].get(name) for name in item_names),
            MIN_IMAGES,
        ),
    ]
    return [
        f"Only {found:.0%} of {what}, expected at least {expected:.0%}"
        for what, found, expected in checks
        if found < expected
    ]


def find_incomplete_codes(comps: dict[str, dict]) -> list[str]:
    """Get the compositions whose planner code is empty or lacks some of their champions."""
    return [
        name
        for name, comp in comps.items()
        if champions_in_code(comp["planner_code"])
        < min(len(comp["champions"]), PLANNER_CODE_CHAMPIONS)
    ]


def champions_in_code(code: str) -> int:
    """Count the champions of a planner code: `02`, three characters for each and the set."""
    slots = [code[i : i + 3] for i in range(2, 2 + 3 * PLANNER_CODE_CHAMPIONS, 3)]
    return sum(slot not in ("", "000") for slot in slots)


def share(values) -> float:
    """Get which part of the values are not empty."""
    results = [bool(value) for value in values]
    return sum(results) / len(results) if results else 0
