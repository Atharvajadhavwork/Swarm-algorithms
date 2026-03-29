#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import rospy
import time
from std_msgs.msg import Bool, Float32, String
from geometry_msgs.msg import Point

from gpr_stack.gpr_manager import GPRManager

class Drone2Leader:
    def __init__(self):
        rospy.init_node("drone2_gpr_leader")

        # =========================
        # INTERNAL STATE
        # =========================
        self.armed = False
        self.current_position = (0.0, 0.0)
        self.battery = 100.0
        self.state = "IDLE" 

        self.gpr = GPRManager()

        # =========================
        # SUBSCRIBERS
        # =========================
        # Relative names allow launch file namespaces like /drone2/arm
        rospy.Subscriber("arm", Bool, self._arm_callback)
        rospy.Subscriber("set_path", Point, self._path_callback)

        # =========================
        # PUBLISHERS
        # =========================
        self.state_pub = rospy.Publisher("state", String, queue_size=10)
        self.plastic_pub = rospy.Publisher("plastic_detection", Point, queue_size=10)
        self.heartbeat_pub = rospy.Publisher("heartbeat", Bool, queue_size=10)
        self.battery_pub = rospy.Publisher("battery", Float32, queue_size=10)
        self.position_pub = rospy.Publisher("current_position", Point, queue_size=10)

        self.rate = rospy.Rate(5)
        rospy.loginfo("Drone-2 Leader Ready")

    def _set_state(self, new_state):
        self.state = new_state
        rospy.loginfo(f"Drone-2 State -> {self.state}")
        self.state_pub.publish(self.state)

    # =========================
    # CALLBACKS
    # =========================
    def _arm_callback(self, msg):
        self.armed = msg.data
        if self.armed:
            self._set_state("ARMED")
        else:
            self._set_state("IDLE")

    def _path_callback(self, msg):
        if not self.armed:
            rospy.logwarn("Drone-2 received path but is NOT ARMED")
            return

        self._set_state("MOVING")
        target = (msg.x, msg.y)
        rospy.loginfo(f"Moving to {target}")
        
        # Simulate flight movement delay
        rospy.sleep(1.5)
        self.current_position = target

        self._perform_gpr_scan()

    # =========================
    # GPR CONTROL
    # =========================
    def _perform_gpr_scan(self):
        self._set_state("SCANNING")
        rospy.loginfo("Starting GPR scan...")

        self.gpr.start_scan()
        result = self.gpr.run_scan()
        self.gpr.stop_scan()

        if result and result.get("detected", False):
            self._set_state("REPORTING")
            
            detection = Point()
            detection.x = self.current_position[0]
            detection.y = self.current_position[1]
            detection.z = result.get("depth", 1.0)

            rospy.loginfo(f"PLASTIC DETECTED at: {detection.x}, {detection.y}")
            self.plastic_pub.publish(detection)

        self._set_state("ARMED")

    # =========================
    # MAIN LOOP
    # =========================
    def run(self):
        while not rospy.is_shutdown():
            # Publish Health & State
            self.heartbeat_pub.publish(True)
            self.state_pub.publish(self.state)
            
            # Publish Position
            pos_msg = Point()
            pos_msg.x = self.current_position[0]
            pos_msg.y = self.current_position[1]
            pos_msg.z = 0.0
            self.position_pub.publish(pos_msg)

            # Battery Drain Simulation
            self.battery -= 0.01 
            self.battery_pub.publish(max(0, self.battery))

            self.rate.sleep()

if __name__ == "__main__":
    try:
        node = Drone2Leader()
        node.run()
    except rospy.ROSInterruptException:
        pass