# -----------------------------
# INTENT SCORING CONFIG
# -----------------------------
MIN_SCORE = 40        # below this → ignore
AMBIGUITY_MARGIN = 10  # scores too close → ambiguous

def intent_node(fuzzy_scores):
    """
    Input:  fuzzy_scores (dict {intent: score})
    Output: (intent, confidence) or (None, 0.0)
    """

    if not fuzzy_scores:
        return None, 0.0

    # Sort intents by score (highest first)
    sorted_intents = sorted(
        fuzzy_scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    best_intent, best_score = sorted_intents[0]

    # Reject weak matches
    if best_score < MIN_SCORE:
        return None, 0.0

    # Check ambiguity (second-best too close)
    if len(sorted_intents) > 1:
        second_score = sorted_intents[1][1]
        if best_score - second_score < AMBIGUITY_MARGIN:
            return None, 0.0

    confidence = best_score / 100.0

    return best_intent, confidence
