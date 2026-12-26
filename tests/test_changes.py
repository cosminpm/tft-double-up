from datetime import date

from app.services.tft_api_fetcher.fetch_changes import fetch_changes

TODAY = date(2026, 12, 26)


def comps(**tiers):
    return {name: {"name": name, "tier": tier} for name, tier in tiers.items()}


def day(day_date, best_pairs):
    return {"date": day_date, "best_pairs": best_pairs}


def names(changes):
    return {key: [comp["name"] for comp in changes[key]] for key in ("up", "down", "new")}


def test_comps_that_go_up_down_or_appear():
    history = [day("2026-12-20", comps(One="B", Two="S", Three="A"))]

    changes = fetch_changes(comps(One="A", Two="A", Three="A", Four="B"), history, TODAY)

    assert changes == {
        "days": 7,
        "up": [{"name": "One", "tier": "A", "old_tier": "B"}],
        "down": [{"name": "Two", "tier": "A", "old_tier": "S"}],
        "new": [{"name": "Four", "tier": "B"}],
    }


def test_compares_with_the_start_of_the_period():
    history = [
        day("2026-12-24", comps(One="A", Two="A")),
        day("2026-12-19", comps(One="C", Two="B")),
        day("2026-12-18", comps(One="S", Two="S")),
    ]

    changes = fetch_changes(comps(One="B", Two="B"), history, TODAY)

    assert names(changes) == {"up": ["One"], "down": [], "new": []}


def test_nothing_changes_without_history_in_the_period():
    history = [day("2026-12-01", comps(One="C"))]

    changes = fetch_changes(comps(One="S", Two="S"), history, TODAY)

    assert names(changes) == {"up": [], "down": [], "new": []}


def test_comps_lost_in_old_files_are_not_new():
    old_format = {"02abc": {"name": "One", "tier": "B"}}
    history = [day("2026-12-19", old_format), day("2026-12-23", comps(One="B", Two="A"))]

    changes = fetch_changes(comps(One="A", Two="A", Three="S"), history, TODAY)

    assert names(changes) == {"up": ["One"], "down": [], "new": ["Three"]}


def test_a_new_set_does_not_make_every_comp_new():
    history = [
        day("2026-12-20", comps(Old="S", Older="A", One="C")),
        day("2026-12-23", comps(One="B", Two="A", Three="A")),
    ]

    changes = fetch_changes(comps(One="A", Two="A", Three="A", Four="A"), history, TODAY)

    assert names(changes) == {"up": ["One"], "down": [], "new": ["Four"]}
