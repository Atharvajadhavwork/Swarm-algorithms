#!/usr/bin/env python3

import rospy
from std_msgs.msg import Float32
from std_msgs.msg import Bool
import time


class SafetyMonitor:

    def __init__(self, state_machine, heartbeat_timeout=3.0):

        self.state_machine = state_machine
        self.heartbeat_timeout = heartbeat_timeout

        self.last_heartbeat_time = time.time()
        self.battery_level = 100.0

        # =========================
        # SUBSCRIBERS
        # =========================

        rospy.Subscriber("/drone2/heartbeat",
                         Bool,
                         self._heartbeat_callback)

        rospy.Subscriber("/drone2/battery",
                         Float32,
                         self._battery_callback)

        rospy.loginfo("Safety Monitor Initialized")

    # =========================
    # CALLBACKS
    # =========================

    def _heartbeat_callback(self, msg):
        if msg.data:
            self.last_heartbeat_time = time.time()

    def _battery_callback(self, msg):
        self.battery_level = msg.data

    # =========================
    # SAFETY CHECK LOOP
    # =========================

    def check_safety(self):

        # Check heartbeat timeout
        if time.time() - self.last_heartbeat_time > self.heartbeat_timeout:
            rospy.logerr("Heartbeat lost! Aborting mission.")
            self._abort()

        # Check battery
        if self.battery_level < 20.0:
            rospy.logwarn("Battery low! Aborting mission.")
            self._abort()

    def _abort(self):
        from state_machine import MissionState
        self.state_machine.set_state(MissionState.ABORT)
