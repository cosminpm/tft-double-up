from httpx import Response
from loguru import logger

from app.services.tft_api_fetcher.models.composition import Composition
from app.services.tft_api_fetcher.models.planner_champ import PlannerChamp
from app.utils.consts import MIN_SET_MATCH
from app.utils.normalize import normalize_champ_name
from app.utils.planner_codes import FALLBACK_PLANNER_CODES


def fetch_planner_numbers(response: Response) -> dict[str, dict[str, int]]:
    """Get the planner number of each champion, by TFT set.

    Args:
    ----
        response (Response): Raw Dragon API response

    Returns:
    -------
        dict[str, dict[str, int]]: For each set, its champions' normalized names and numbers. The
            sets and champions missing from the response come from FALLBACK_PLANNER_CODES.

    """
    numbers: dict[str, dict[str, int]] = {
        tft_set: {
            normalize_champ_name(champ["display_name"]): champ["team_planner_code"]
            for champ in champs
        }
        for tft_set, champs in response.json().items()
    }
    for tft_set, fallback in FALLBACK_PLANNER_CODES.items():
        numbers[tft_set] = {**fallback, **numbers.get(tft_set, {})}
    return numbers


def get_tft_set(numbers: dict[str, dict[str, int]], champion_names: set[str]) -> str | None:
    """Get the TFT set the given champions belong to.

    Several sets are listed at once and the newest one may be missing, so the set is chosen by
    how many of the champions it contains.

    Args:
    ----
        numbers (dict[str, dict[str, int]]): The planner number of each champion, by TFT set.
        champion_names (set[str]): Normalized names of the champions in the top compositions.

    Returns:
    -------
        str | None: The set name, for example TFTSet17, or None if no set matches the champions.

    """
    matches: dict[str, int] = {
        tft_set: len(champion_names & champs.keys()) for tft_set, champs in numbers.items()
    }
    best_set = max(matches, key=lambda tft_set: matches[tft_set], default=None)
    if best_set is None or matches[best_set] < MIN_SET_MATCH * max(len(champion_names), 1):
        logger.warning(f"No TFT set matches the current champions, planner codes empty: {matches}")
        return None
    return best_set


def build_planner_champs(numbers: dict[str, int]) -> dict[str, PlannerChamp]:
    """Build the planner champions of a set from their numbers, for example 538 is 21a."""
    return {
        name: PlannerChamp(name=name, planner_code=number, planner_hex=number)  # type: ignore[arg-type]
        for name, number in numbers.items()
    }


def composition_to_planner_code(
    composition: Composition, planner_champs: dict[str, PlannerChamp], tft_set: str
) -> str:
    """Build the TFT set code for a given composition.

    Args:
    ----
        composition (Composition): The team composition to convert into a planner code.
        planner_champs (dict[str, PlannerChamp]): Mapping of champion names to their corresponding
            PlannerChamp objects, used to generate the correct code.
        tft_set (str): The TFT set identifier (e.g., "set10") to ensure compatibility with
            the correct set format.

    Returns:
    -------
        str: The encoded planner code representing the given composition.

    """
    champions: list[str] = sorted([champion.name for champion in composition.champions])

    query = ""
    for champion in champions:
        if champion in planner_champs:
            query += planner_champs[champion].planner_hex

    query = query.ljust(30, "0")
    return "02" + query + tft_set
