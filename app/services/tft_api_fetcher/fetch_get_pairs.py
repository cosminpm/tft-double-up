import heapq
from collections import Counter

from app.services.tft_api_fetcher.models.composition import Composition
from app.services.tft_api_fetcher.models.response.best_pairs_model import (
    CompositionSortedByChampionTier,
)
from app.utils.consts import NUMBER_OF_COLLISIONS, SAME_PLAY_STYLE_SCORE, TIER_ORDER


def fetch_pairs(comps: list[Composition], top_n: int = 3) -> dict[Composition, list[Composition]]:
    """Get the best pairs for all the compositions based on multiple scoring factors.

    The compositions that need an augment get pairs, but they are never the pair of another one:
    most games the teammate is not offered that augment, so they can't play it.
    """

    def number_of_collisions(c1: Composition, c2: Composition) -> float:
        # More than 2 collisions
        overlap = c1.champions & c2.champions

        if len(overlap) > NUMBER_OF_COLLISIONS:
            return -1
        # At least one of the collisions is a carry in either composition
        if any(champ.is_carry for champ in [*c1.champions, *c2.champions] if champ in overlap):
            return -1
        return 1.0 / (1 + len(overlap))

    def last_b_tiers(c1: Composition, c2: Composition) -> float:
        if TIER_ORDER["B"] > c1.tier_value or TIER_ORDER["B"] > c2.tier_value:
            return -1
        return (c1.tier_value + c2.tier_value) / 2.0

    def reroll_vs_fast_8(c1: Composition, c2: Composition) -> float:
        if "Roll" in c2.play_style and "Roll" in c1.play_style:
            return SAME_PLAY_STYLE_SCORE
        if "Roll" not in c2.play_style and "Roll" not in c1.play_style:
            return SAME_PLAY_STYLE_SCORE
        return 0

    def shared_items(c1: Composition, c2: Composition) -> int:
        return (item_count(c1) & item_count(c2)).total()

    def total_pair_score(c1: Composition, c2: Composition) -> tuple[float, int] | None:
        """Combine all valid scoring factors. If any return -1 → skip pair.

        The shared items only decide between pairs that are otherwise equally good.
        """
        collisions = number_of_collisions(c1, c2)
        tiers = last_b_tiers(c1, c2)
        if -1 in (collisions, tiers):
            return None
        score = sum([collisions * 100, tiers * 10, reroll_vs_fast_8(c1, c2)])
        # Without rounding, equally good pairs can differ in the last decimal
        return round(score, 6), -shared_items(c1, c2)

    # Every composition is kept, even if no other one is a valid pair for it
    result: dict[Composition, list[tuple[tuple[float, int], Composition]]] = {
        comp: [] for comp in comps
    }

    for i, comp_1 in enumerate(comps):
        for j in range(i + 1, len(comps)):
            comp_2 = comps[j]
            score = total_pair_score(comp_1, comp_2)
            if score is None:
                continue

            for comp, pair in ((comp_1, comp_2), (comp_2, comp_1)):
                if pair.needs_augment:
                    continue
                heapq.heappush(result[comp], (score, pair))
                if len(result[comp]) > top_n:
                    heapq.heappop(result[comp])

    final_result: dict[Composition, list[Composition]] = {
        comp: [comp_obj for _, comp_obj in sorted(heap, key=lambda x: x[0], reverse=True)]
        for comp, heap in result.items()
    }

    return final_result


def item_count(comp: Composition) -> Counter[str]:
    """Count the finished items a composition needs."""
    return Counter(item.name for champion in comp.champions for item in champion.items)


def sorted_best_pairs(raw_pairs: dict[Composition, list[Composition]]) -> dict[str, dict]:
    """Convert a mapping of compositions to a dict keyed by composition name.

    Planner codes are not used as keys because they can be empty or shared by several
    compositions, which would make them overwrite each other.

    Args:
    ----
        raw_pairs: Dict mapping a main `Composition` to a list of paired `Composition` objects.

    Returns:
    -------
        Dict of composition name → composition data with `pairs` as a list of paired names.

    """
    keys: dict[Composition, str] = unique_keys(list(raw_pairs))
    result: dict[str, dict] = {}
    for key, pairs in raw_pairs.items():
        sorted_key = CompositionSortedByChampionTier(
            name=keys[key],
            champions=list(key.champions),
            tier=key.tier,
            play_style=key.play_style,
            planner_code=key.planner_code,
            needs_augment=key.needs_augment,
        )
        result[keys[key]] = {
            **sorted_key.model_dump(),
            "pairs": [keys[pair] for pair in pairs],
        }
    return result


def unique_keys(comps: list[Composition]) -> dict[Composition, str]:
    """Give each composition its name as key, adding a number if the name is repeated."""
    keys: dict[Composition, str] = {}
    used: set[str] = set()
    for comp in comps:
        key, n = comp.name, 2
        while key in used:
            key, n = f"{comp.name} ({n})", n + 1
        used.add(key)
        keys[comp] = key
    return keys
