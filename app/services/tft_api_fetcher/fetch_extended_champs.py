from httpx import Response
from loguru import logger

from app.services.tft_api_fetcher.models.composition import Composition
from app.services.tft_api_fetcher.models.planner_champ import PlannerChamp
from app.utils.consts import MIN_SET_MATCH
from app.utils.normalize import normalize_champ_name


def get_tft_set(response: Response, champion_names: set[str]) -> str | None:
    """Get the TFT set the given champions belong to.

    The Raw Dragon API lists several sets at once and may not have the newest one yet, so the
    set is chosen by how many of the champions it contains.

    Args:
    ----
        response (Response): Raw Dragon API response
        champion_names (set[str]): Normalized names of the champions in the top compositions.

    Returns:
    -------
        str | None: The set name, for example TFTSet17, or None if no set matches the champions.

    """
    matches: dict[str, int] = {
        tft_set: len(
            champion_names & {normalize_champ_name(champ["display_name"]) for champ in champs}
        )
        for tft_set, champs in response.json().items()
    }
    best_set = max(matches, key=lambda tft_set: matches[tft_set], default=None)
    if best_set is None or matches[best_set] < MIN_SET_MATCH * max(len(champion_names), 1):
        logger.warning(f"No TFT set matches the current champions, planner codes empty: {matches}")
        return None
    return best_set


def fetch_planner_composition(response: Response, tft_set: str) -> dict[str, PlannerChamp]:
    """Fetch the planner code for each champion, for example 21a.

    Args:
    ----
        response (Response): Raw Dragon API response
        tft_set (str): The TFT set to read the champions from, for example TFTSet17

    Returns:
    -------
        dict[str, PlannerChamp]

    """
    tft_characters: dict[str, PlannerChamp] = {}
    for character in response.json()[tft_set]:
        planner_champ: PlannerChamp = PlannerChamp(
            name=normalize_champ_name(character["display_name"]),
            planner_code=character["team_planner_code"],
            planner_hex=character["team_planner_code"],
        )
        tft_characters[planner_champ.name] = planner_champ
    return tft_characters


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
