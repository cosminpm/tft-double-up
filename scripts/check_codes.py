"""Fail if the published compositions lack planner codes, so that GitHub warns about it.

It runs after publishing: without codes the website only hides the copy buttons.
"""

import json
import sys
from pathlib import Path

from app.services.tft_api_fetcher.check_data import find_incomplete_codes

if __name__ == "__main__":
    data = json.loads(Path("data/current.json").read_text(encoding="utf-8"))
    if incomplete := find_incomplete_codes(data["best_pairs"]):
        sys.exit(
            f"The data was published, but {len(incomplete)} compositions have an incomplete "
            f"planner code: {', '.join(incomplete)}. Add the numbers of the missing champions "
            "to app/utils/planner_codes.py"
        )
