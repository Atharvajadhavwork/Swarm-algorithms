from rapidfuzz import fuzz

# -----------------------------
# KNOWN COMMAND PHRASES
# -----------------------------
COMMANDS = {
    "TAKEOFF": ["takeoff", "take off", "take of", "tek of", "lift off"],
    "FORWARD": ["forward", "for ward", "move forward", "go ahead"],
    "LEFT": ["left", "move left", "go left"],
    "RIGHT": ["right", "move right", "go right"],
    "STOP": ["stop", "hold", "hover", "wait"],
    "LAND": ["land", "come down", "touch down"]
}

def fuzzy_node(normalized_text):
    """
    Input:  normalized_text (string)
    Output: dict {intent: similarity_score (0–100)}
    """

    if not normalized_text:
        return {}

    scores = {}

    for intent, phrases in COMMANDS.items():
        best_score = 0
        for phrase in phrases:
            score = fuzz.partial_ratio(normalized_text, phrase)
            best_score = max(best_score, score)
        scores[intent] = best_score

    return scores
