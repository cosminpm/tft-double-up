from datetime import date

from app.services.tft_api_fetcher.fetch_weeks import build_week, find_past_weeks

SATURDAY = date(2026, 12, 26)
OLD_SET = ("garen", "lux")
NEW_SET = ("ahri", "bard")


def comp(name, *champions, code=""):
    return {
        "name": name,
        "tier": "S",
        "play_style": "Fast 8",
        "planner_code": code,
        "champions": [
            {"name": champion, "items": [], "tier": "1", "is_3_star": False, "is_carry": False}
            for champion in champions
        ],
        "pairs": [],
    }


def day(day_date, champions=NEW_SET):
    return {
        "date": day_date,
        "best_pairs": {name: comp(name, name) for name in champions},
        "champion_weapon_images": {name: f"{name}.png" for name in champions},
    }


def test_each_week_has_the_data_it_ended_with():
    history = [day("2026-12-05"), day("2026-12-08"), day("2026-12-14"), day("2026-12-23")]

    weeks = find_past_weeks(day("2026-12-26"), history, SATURDAY)

    assert {end: data["date"] for end, data in weeks.items()} == {
        "2026-12-20": "2026-12-23",
        "2026-12-13": "2026-12-14",
        "2026-12-06": "2026-12-08",
    }


def test_the_current_data_is_used_if_nothing_changed_since_the_week_ended():
    weeks = find_past_weeks(day("2026-12-26"), [day("2026-12-16")], SATURDAY)

    assert {end: data["date"] for end, data in weeks.items()} == {"2026-12-20": "2026-12-26"}


def test_weeks_of_other_sets_are_left_out():
    history = [day("2026-12-01", OLD_SET), day("2026-12-13", OLD_SET), day("2026-12-22")]

    assert list(find_past_weeks(day("2026-12-26"), history, SATURDAY)) == ["2026-12-20"]


def test_the_week_is_not_over_on_sunday():
    history = [day("2026-12-13"), day("2026-12-20")]

    assert list(find_past_weeks(day("2026-12-20"), history, date(2026, 12, 20))) == ["2026-12-13"]
    assert "2026-12-20" in find_past_weeks(day("2026-12-21"), history, date(2026, 12, 21))


def test_pairs_and_codes_are_made_again():
    data = {
        "best_pairs": {
            "0200": {**comp("One", "ahri", code="0200"), "pairs": ["0201"]},
            "0201": comp("Two", "bard", code="0201"),
        },
        "champion_weapon_images": {"ahri": "ahri.png"},
    }

    week = build_week("2026-12-20", data, {"TFTSet19": {"ahri": 1, "bard": 2}})

    assert (week["start"], week["end"]) == ("2026-12-14", "2026-12-20")
    assert week["best_pairs"]["One"]["pairs"] == ["Two"]
    assert week["best_pairs"]["One"]["planner_code"] == "02001" + "0" * 27 + "TFTSet19"
