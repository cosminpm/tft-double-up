from types import SimpleNamespace

from app.services.tft_api_fetcher.fetch_extended_champs import get_tft_set
from app.services.tft_api_fetcher.fetch_get_pairs import fetch_pairs, sorted_best_pairs
from app.services.tft_api_fetcher.fetch_top_compositions import fetch_top_compositions
from app.services.tft_api_fetcher.models.composition import Champion, Composition


def planner_response(**sets):
    data = {
        tft_set: [
            {"display_name": name, "team_planner_code": code}
            for code, name in enumerate(names, start=1)
        ]
        for tft_set, names in sets.items()
    }
    return SimpleNamespace(json=lambda: data)


def page_response(comps):
    html = "".join(
        f'<div class="team-portrait"><div class="team-rank">A</div>'
        f'<div class="team-name-elipsis">{name}</div><div class="team-playstyle">Fast 8</div>'
        + "".join(
            f'<div class="characters-item c1"><div class="team-character-name">{champ}</div></div>'
            for champ in champs
        )
        + "</div>"
        for name, champs in comps.items()
    )
    return SimpleNamespace(content=html.encode())


def comp(name, *champs, planner_code=""):
    return Composition(
        name=name,
        tier="A",
        play_style="Fast 8",
        champions={Champion(name=champ, tier="1") for champ in champs},
        planner_code=planner_code,
    )


def test_comps_with_the_same_planner_code_are_all_kept():
    comps = [comp("One", "ahri"), comp("Two", "bard"), comp("Three", "ekko")]

    result = sorted_best_pairs(fetch_pairs(comps))

    assert set(result) == {"One", "Two", "Three"}
    assert set(result["One"]["pairs"]) == {"Two", "Three"}


def test_comps_with_the_same_name_are_all_kept():
    comps = [comp("One", "ahri"), comp("One", "bard"), comp("Two", "ekko")]

    result = sorted_best_pairs(fetch_pairs(comps))

    assert set(result) == {"One", "One (2)", "Two"}
    assert set(result["Two"]["pairs"]) == {"One", "One (2)"}


def test_set_is_the_one_with_the_champions_not_the_first():
    response = planner_response(TFTSet17=["Ahri", "Bard"], TFTSet18=["Ahri", "Kai'Sa", "Ekko"])

    assert get_tft_set(response, {"ahri", "kaisa", "ekko"}) == "TFTSet18"
    assert get_tft_set(response, {"ahri", "bard"}) == "TFTSet17"


def test_no_set_when_the_current_one_is_missing():
    response = planner_response(TFTSet17=["Ahri", "Bard"], TFTSet18=["Ahri", "Ekko"])

    assert get_tft_set(response, {"ahri", "zoe", "jinx"}) is None
    assert get_tft_set(planner_response(), {"ahri"}) is None


def test_planner_codes_use_the_matching_set():
    page = page_response({"One": ["Ahri", "Ekko"], "Two": ["Kai'Sa"]})
    planner = planner_response(TFTSet17=["Ahri", "Bard"], TFTSet18=["Ahri", "Kai'Sa", "Ekko"])

    codes = {c.name: c.planner_code for c in fetch_top_compositions(page, planner)}

    assert codes["One"] == "02" + "001003".ljust(30, "0") + "TFTSet18"
    assert codes["Two"] == "02" + "002".ljust(30, "0") + "TFTSet18"


def test_planner_codes_are_empty_when_the_set_is_missing():
    page = page_response({"One": ["Zoe"], "Two": ["Jinx"]})

    comps = fetch_top_compositions(page, planner_response(TFTSet17=["Ahri", "Bard"]))

    assert [c.name for c in comps] == ["One", "Two"]
    assert {c.planner_code for c in comps} == {""}
