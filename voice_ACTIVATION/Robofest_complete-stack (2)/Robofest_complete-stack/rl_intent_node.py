import pickle
import numpy as np

ACTIONS = ["TAKEOFF", "LAND", "STOP", "FORWARD", "LEFT", "RIGHT", "NONE"]

def rl_intent_node(raw_text, fuzzy_scores):
    try:
        with open("drone_brain.pkl", "rb") as f:
            q_table = pickle.load(f)
    except:
        return None, 0.0 # Fallback if no brain exists

    if raw_text in q_table:
        # Pick the action with the highest Q-value
        best_action_idx = np.argmax(q_table[raw_text])
        intent = ACTIONS[best_action_idx]
        return intent, 1.0 # High confidence because it's a learned behavior
    
    return None, 0.0