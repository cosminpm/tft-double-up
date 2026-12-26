TIER_ORDER = {"S": 1, "A": 0.8, "B": 0.6, "C": 0.4, "D": 0.2, "F": 0}
NUMBER_OF_COLLISIONS: int = 2
# Share of the champions a TFT set must contain to be the one being played. Champions return
# between sets, so a wrong set still matches about a third of them.
MIN_SET_MATCH: float = 0.8
# Period covered by the changes shown on the website
CHANGES_DAYS: int = 7
# Share of the compositions two days must have in common to belong to the same TFT set
MIN_SHARED_COMPS: float = 0.5
