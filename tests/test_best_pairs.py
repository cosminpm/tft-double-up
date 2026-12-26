from types import SimpleNamespace

from app.services.tft_api_fetcher.fetch_extended_champs import fetch_planner_numbers, get_tft_set
from app.services.tft_api_fetcher.fetch_get_pairs import fetch_pairs, sorted_best_pairs
from app.services.tft_api_fetcher.fetch_top_compositions import fetch_top_compositions
from app.services.tft_api_fetcher.models.composition import Champion, Composition, Item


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


def comp(name, *champs, carry=None):
    items = [Item(name="deathblade"), Item(name="infinity edge")]
    return Composition(
        name=name,
        tier="A",
        play_style="Fast 8",
        champions={
            Champion(name=champ, tier="1", items=items if champ == carry else [])
            for champ in champs
        },
    )


def styled_comp(name, tier, play_style, *items):
    champion = Champion(name=name, tier="1", items=[Item(name=item) for item in items])
    return Composition(name=name, tier=tier, play_style=play_style, champions={champion})


def best_pairs_of(first, *others):
    return [pair.name for pair in fetch_pairs([first, *others], top_n=2)[first]]


def pairs_by_name(comps):
    return {c.name: {pair.name for pair in pairs} for c, pairs in fetch_pairs(comps).items()}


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
    assert all(c["name"] == key for key, c in result.items())


def test_set_is_the_one_with_the_champions_not_the_first():
    numbers = {"TFTSet17": {"ahri": 1, "bard": 2}, "TFTSet18": {"ahri": 1, "kaisa": 2, "ekko": 3}}

    assert get_tft_set(numbers, {"ahri", "kaisa", "ekko"}) == "TFTSet18"
    assert get_tft_set(numbers, {"ahri", "bard"}) == "TFTSet17"


def test_no_set_when_the_current_one_is_missing():
    numbers = {"TFTSet17": {"ahri": 1, "bard": 2}, "TFTSet18": {"ahri": 1, "ekko": 2}}

    assert get_tft_set(numbers, {"ahri", "zoe", "jinx"}) is None
    assert get_tft_set({}, {"ahri"}) is None


def test_planner_codes_use_the_matching_set():
    page = page_response({"One": ["Ahri", "Ekko"], "Two": ["Kai'Sa"]})
    planner = planner_response(TFTSet17=["Ahri", "Bard"], TFTSet18=["Ahri", "Kai'Sa", "Ekko"])

    codes = {c.name: c.planner_code for c in fetch_top_compositions(page, planner)}

    assert codes["One"] == "02" + "001003".ljust(30, "0") + "TFTSet18"
    assert codes["Two"] == "02" + "002".ljust(30, "0") + "TFTSet18"


def test_planner_codes_are_empty_when_the_set_is_missing():
    page = page_response({"One": ["Unknown"], "Two": ["New Champion"]})

    comps = fetch_top_compositions(page, planner_response(TFTSet17=["Ahri", "Bard"]))

    assert [c.name for c in comps] == ["One", "Two"]
    assert {c.planner_code for c in comps} == {""}


def test_comps_sharing_a_carry_are_not_paired():
    comps = [
        comp("One", "ahri", "bard", carry="ahri"),
        comp("Two", "ahri", "ekko", carry="ahri"),
        comp("Three", "zoe"),
    ]

    assert pairs_by_name(comps) == {"One": {"Three"}, "Two": {"Three"}, "Three": {"One", "Two"}}


def test_a_champion_that_is_a_carry_in_only_one_comp_also_counts():
    carry, plain = comp("One", "ahri", "bard", carry="ahri"), comp("Two", "ahri", "ekko")

    assert pairs_by_name([carry, plain]) == {"One": set(), "Two": set()}
    assert pairs_by_name([plain, carry]) == {"One": set(), "Two": set()}


def test_comps_sharing_more_than_two_champions_are_not_paired():
    comps = [
        comp("One", "ahri", "bard", "ekko"),
        comp("Two", "ahri", "bard", "ekko", "zoe"),
        comp("Three", "ahri", "bard"),
    ]

    assert pairs_by_name(comps) == {"One": {"Three"}, "Two": {"Three"}, "Three": {"One", "Two"}}


def test_pairs_that_share_fewer_items_go_first():
    first = styled_comp("first", "A", "Fast 8", "deathblade", "deathblade", "infinity edge")
    others = [
        styled_comp("same", "A", "Fast 8", "deathblade", "deathblade", "infinity edge"),
        styled_comp("one", "A", "Fast 8", "deathblade", "blue buff", "blue buff"),
        styled_comp("two", "A", "Fast 8", "deathblade", "deathblade", "blue buff"),
    ]

    assert best_pairs_of(first, *others) == ["one", "two"]
    assert best_pairs_of(first, *reversed(others)) == ["one", "two"]


def test_items_matter_less_than_the_champions_tier_and_play_style():
    first = styled_comp("first", "S", "Slow Roll (6)", "deathblade", "infinity edge")
    repeated = styled_comp("repeated", "S", "Slow Roll (6)", "blue buff")
    repeated.champions.add(Champion(name="ahri", tier="1"))
    first.champions.add(Champion(name="ahri", tier="1"))
    same_tier = styled_comp("same tier", "S", "Slow Roll (6)", "deathblade", "infinity edge")
    same_style = styled_comp("same style", "A", "Slow Roll (7)", "deathblade", "infinity edge")
    other_style = styled_comp("other style", "S", "Fast 8", "blue buff")
    low_tier = styled_comp("low tier", "B", "Slow Roll (5)", "blue buff")

    assert best_pairs_of(first, repeated, same_style, same_tier) == ["same tier", "same style"]
    assert best_pairs_of(first, other_style, same_style) == ["same style", "other style"]
    assert best_pairs_of(first, low_tier, other_style) == ["other style", "low tier"]


def test_comps_that_need_an_augment_are_not_recommended_but_get_pairs():
    one, two = comp("One", "ahri"), comp("Two", "bard")
    first, second = comp("First", "ekko"), comp("Second", "zoe")
    first.needs_augment = second.needs_augment = True
    comps = [one, first, second, two]
    normal = {"One", "Two"}
    expected = {"One": {"Two"}, "Two": {"One"}, "First": normal, "Second": normal}

    assert pairs_by_name(comps) == expected
    assert pairs_by_name(comps[::-1]) == expected


def test_the_augment_label_is_read_next_to_the_play_style():
    page = page_response({"One": ["Ahri"], "Two": ["Bard"]})
    style = b'<div class="team-playstyle">Fast 8</div>'
    label = b'<div class="team-playstyle augment">Augment</div>'
    page.content = page.content.replace(style, style + label, 1)

    comps = fetch_top_compositions(page, planner_response(TFTSet18=["Ahri", "Bard"]))
    result = sorted_best_pairs(fetch_pairs(comps))

    assert {name: c["needs_augment"] for name, c in result.items()} == {"One": True, "Two": False}
    assert {c["play_style"] for c in result.values()} == {"Fast 8"}
    assert {name: c["pairs"] for name, c in result.items()} == {"One": ["Two"], "Two": []}


def test_a_comp_without_valid_pairs_is_kept():
    comps = [comp("One", "ahri", carry="ahri"), comp("Two", "ahri", carry="ahri")]

    result = sorted_best_pairs(fetch_pairs(comps))

    assert {name: c["pairs"] for name, c in result.items()} == {"One": [], "Two": []}


def test_set_19_codes_come_from_the_fallback():
    page = page_response({"One": ["Akali K/DA", "Dr. Mundo", "Zoe"]})

    [one] = fetch_top_compositions(page, planner_response(TFTSet18=["Ahri", "Bard"]))

    assert one.planner_code == "02" + "3ec3fb445".ljust(30, "0") + "TFTSet19"


def test_numbers_from_the_api_win_over_the_fallback():
    numbers = fetch_planner_numbers(planner_response(TFTSet19=["Ahri"]))["TFTSet19"]

    assert numbers["ahri"] == 1
    assert numbers["zoe"] == 1093
