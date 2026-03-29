#!/usr/bin/env python3

import rospy


class StateMachine:
    """State machine for managing central agent mission states."""
    
    def __init__(self):
        """Initialize the state machine with IDLE state."""
        self._state = "IDLE"
        rospy.loginfo(f"StateMachine initialized with state: {self._state}")
    
    def current_state(self):
        """Get the current state."""
        return self._state
    
    def set(self, new_state):
        """Set a new state."""
        self._state = new_state
        rospy.loginfo(f"StateMachine transitioned to: {self._state}")
    
    def is_state(self, state):
        """Check if current state matches given state."""
        return self._state == state
