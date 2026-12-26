TIER_ORDER = {"S": 1, "A": 0.8, "B": 0.6, "C": 0.4, "D": 0.2, "F": 0}
NUMBER_OF_COLLISIONS: int = 2
# A partner one tier lower is worth 1 point less and one two tiers lower, 2 points. So an A tier
# with the same play style goes before an S tier with another one, but a B tier does not.
SAME_PLAY_STYLE_SCORE: float = 1.5
# Share of the champions a TFT set must contain to be the one being played. Champions return
# between sets, so a wrong set still matches about a third of them.
MIN_SET_MATCH: float = 0.8
# Period covered by the changes shown on the website
CHANGES_DAYS: int = 7
# Share of the compositions two days must have in common to belong to the same TFT set
MIN_SHARED_COMPS: float = 0.5
# Limits to publish the data. They are well below the lowest values seen since March 2026: 25
# compositions, 96% with a carry, all with pairs and 97% of the items with image.
MIN_COMPS: int = 15
MIN_COMPLETE_COMPS: float = 0.5
MIN_IMAGES: float = 0.8
