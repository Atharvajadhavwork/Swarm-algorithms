import pandas as pd
import numpy as np
import pickle

# --- RL HYPERPARAMETERS ---
ALPHA = 0.1   # Learning rate
GAMMA = 0.9   # Discount factor (importance of future rewards)
ACTIONS = ["TAKEOFF", "LAND", "STOP", "FORWARD", "LEFT", "RIGHT", "NONE"]

def train_from_log(csv_file):
    # Load your logged data
    df = pd.read_csv(csv_file)
    
    # Initialize Q-Table (State: Intent String, Action: Drone Command)
    # In a real system, 'State' would be the fuzzy score vector
    q_table = {}

    for index, row in df.iterrows():
        state = row['Raw_Text'] # Simplified state for now
        action = row['Intent']
        confidence = float(row['Confidence'])
        status = row['Status']

        # 1. CALCULATE REWARD
        reward = 0
        if status == "EXECUTED":
            reward = 10 if confidence > 0.8 else 5
        elif status == "BLOCKED":
            reward = -10 # Penalty for failing to follow a command
        
        # 2. UPDATE Q-VALUE (Bellman Equation)
        if state not in q_table:
            q_table[state] = np.zeros(len(ACTIONS))
        
        action_idx = ACTIONS.index(action) if action in ACTIONS else 6
        
        # Q(s,a) = Q(s,a) + alpha * (reward + gamma * max(Q(s')) - Q(s,a))
        q_table[state][action_idx] += ALPHA * (reward - q_table[state][action_idx])

    # Save the "Brain"
    with open("drone_brain.pkl", "wb") as f:
        pickle.dump(q_table, f)
    print("🧠 RL Training Complete. 'drone_brain.pkl' updated.")

if __name__ == "__main__":
    train_from_log("flight_data_log.csv")