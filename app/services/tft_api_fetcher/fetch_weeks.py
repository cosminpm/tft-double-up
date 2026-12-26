from datetime import date, timedelta

from app.services.tft_api_fetcher.fetch_extended_champs import build_planner_champs, get_tft_set
from app.services.tft_api_fetcher.fetch_get_pairs import fetch_pairs, sorted_best_pairs
from app.services.tft_api_fetcher.fetch_top_compositions import build_planner_codes
from app.services.tft_api_fetcher.models.composition import Champion, Composition
from app.utils.consts import MIN_SET_MATCH


def find_past_weeks(current: dict, history: list[dict], today: date) -> dict[str, dict]:
    """Get the data each past week ended with, back to the start of the current TFT set.

    Args:
    ----
        current: The current data.
        history: The files of `data/history`. Each one has the data as it was until its `date`.
        today: The date of the current data.

    Returns:
    -------
        The data of each week by its last day, a Sunday. The most recent week goes first.

    """
    days = sorted(history, key=lambda day: day["date"])
    weeks: dict[str, dict] = {}
    end = today - timedelta(days=today.isoweekday())
    while days and end.isoformat() >= days[0]["date"]:
        data = next((day for day in days if day["date"] >= end.isoformat()), current)
        if not is_same_set(current["best_pairs"], data["best_pairs"]):
            break
        weeks[end.isoformat()] = data
        end -= timedelta(days=7)
    return weeks


def build_week(end: str, data: dict, planner_numbers: dict[str, dict[str, int]]) -> dict:
    """Build the file of a past week.

    The pairs and planner codes are made again, because old files have wrong ones.
    """
    comps = [
        Composition(
            name=comp["name"],
            tier=comp["tier"],
            play_style=comp["play_style"],
            needs_augment=comp.get("needs_augment", False),
            champions={Champion.model_validate(champion) for champion in comp["champions"]},
        )
        for comp in data["best_pairs"].values()
    ]
    tft_set = get_tft_set(planner_numbers, champion_names(data["best_pairs"]))
    if tft_set is not None:
        comps = build_planner_codes(comps, build_planner_champs(planner_numbers[tft_set]), tft_set)
    return {
        **week_dates(end),
        "best_pairs": sorted_best_pairs(fetch_pairs(comps)),
        "champion_weapon_images": data["champion_weapon_images"],
    }


def week_dates(end: str) -> dict[str, str]:
    """Get the first and last day of a week from the last one."""
    return {"start": (date.fromisoformat(end) - timedelta(days=6)).isoformat(), "end": end}


def is_same_set(comps: dict[str, dict], old_comps: dict[str, dict]) -> bool:
    """Tell if both use the champions of the same TFT set."""
    names, old_names = champion_names(comps), champion_names(old_comps)
    return len(names & old_names) >= MIN_SET_MATCH * min(len(names), len(old_names))


def champion_names(comps: dict[str, dict]) -> set[str]:
    """Get the names of all the champions in the compositions."""
    return {champion["name"] for comp in comps.values() for champion in comp["champions"]}
