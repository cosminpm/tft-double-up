import pytest

from app.services.tft_api_fetcher.check_data import find_incomplete_codes, find_problems


def make_data(n_comps=20, **changes):
    champion = {"name": "ahri", "items": [{"name": "deathblade"}], "is_carry": True}
    comp = {"champions": [champion], "pairs": ["Comp 1"], "planner_code": "02abc" + "0" * 27}
    return {
        "best_pairs": {f"Comp {i}": {**comp, **changes} for i in range(n_comps)},
        "champion_weapon_images": {"ahri": "ahri.png"},
        "item_images": {"deathblade": "deathblade.png"},
    }


def test_good_data_has_no_problems():
    assert find_problems(make_data()) == []


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        (make_data(n_comps=0), "Only 0 compositions"),
        (make_data(n_comps=5), "Only 5 compositions"),
        (make_data(champions=[]), "compositions with champions"),
        (make_data(pairs=[]), "compositions with pairs"),
        (
            make_data(champions=[{"name": "ahri", "items": [], "is_carry": False}]),
            "compositions with a carry",
        ),
        ({**make_data(), "champion_weapon_images": {}}, "champions with image"),
        ({**make_data(), "item_images": {}}, "items with image"),
    ],
)
def test_bad_data_is_detected(data, problem):
    assert any(problem in found for found in find_problems(data))


def test_missing_codes_do_not_stop_the_data_but_are_reported():
    empty, partial = make_data(planner_code=""), make_data(planner_code="02" + "0" * 30 + "TFTSet19")

    assert find_problems(empty) == []
    assert len(find_incomplete_codes(empty["best_pairs"])) == 20
    assert len(find_incomplete_codes(partial["best_pairs"])) == 20
    assert find_incomplete_codes(make_data()["best_pairs"]) == []
