import re

FILLER_WORDS = {
    "uh", "umm", "um", "please", "can", "you", "could", "now", "hey", "okay", "ok",
    "drone", "robot", "machine", "the", "a", "an" # Added redundant drone words
}

def normalize_node(text):
    if not text: return None
    text = text.lower()
    text = re.sub(r"[^a-z\s]", "", text)
    
    # Simple lemmatization: convert "landing" to "land", "moving" to "move"
    text = text.replace("landing", "land").replace("moving", "move")
    
    tokens = [t for t in text.split() if t not in FILLER_WORDS]
    return " ".join(tokens)