#!/usr/bin/env python3

from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import rospy
from state_machine import StateMachine


class CentralAgent:

    def __init__(self):
        rospy.init_node("central_agent")

        self.sm = StateMachine()

        rospy.loginfo("Central Agent Ready")
        self.rate = rospy.Rate(5)

        self.bridge = CvBridge()

        self.image_sub = rospy.Subscriber(
            "/drone1/down_camera/image_raw",
            Image,
            self.image_callback
        )

        rospy.loginfo("Drone-1 Vision System Initialized")

    # -------------------------------------------------
    # CAMERA CALLBACK
    # -------------------------------------------------

    def image_callback(self, msg):

        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            rospy.logerr(f"CV Bridge error: {e}")
            return

        detected = self.detect_plastic(frame)

        if detected:
            rospy.loginfo("Plastic Target Detected 🚨")
            self.trigger_mission()

    # -------------------------------------------------
    # PLASTIC DETECTION
    # -------------------------------------------------

    def detect_plastic(self, frame):

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # ORANGE color mask
        lower_orange = np.array([5, 100, 100])
        upper_orange = np.array([20, 255, 255])

        mask = cv2.inRange(hsv, lower_orange, upper_orange)

        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        for cnt in contours:
            area = cv2.contourArea(cnt)

            if area > 200:  # noise filter
                return True

        return False

    # -------------------------------------------------
    # MISSION TRIGGER
    # -------------------------------------------------

    def trigger_mission(self):

        rospy.loginfo("Triggering next mission phase...")
        rospy.loginfo("Mission Activated")

        # Example: change state
        self.sm.set("READY")

    # -------------------------------------------------
    # MAIN LOOP
    # -------------------------------------------------

    def run(self):

        while not rospy.is_shutdown():

            state = self.sm.current_state()

            if state == "IDLE":
                rospy.loginfo("Waiting for voice trigger...")

            elif state == "READY":
                rospy.loginfo("Checking mission readiness...")
                self.sm.set("VALIDATE")

            elif state == "VALIDATE":
                rospy.loginfo("Validating systems...")
                self.sm.set("DEPLOY")

            elif state == "DEPLOY":
                rospy.loginfo("Deploying GPR drones...")
                self.sm.set("SCAN")

            elif state == "SCAN":
                rospy.loginfo("Scanning in progress...")
                self.sm.set("PROCESS")

            elif state == "PROCESS":
                rospy.loginfo("Processing plastic map...")
                self.sm.set("PLAN_SAFE_PATH")

            elif state == "PLAN_SAFE_PATH":
                rospy.loginfo("Planning safe path...")
                self.sm.set("EXECUTE_SAFE")

            elif state == "EXECUTE_SAFE":
                rospy.loginfo("Executing safe drone...")
                self.sm.set("COMPLETE")

            elif state == "COMPLETE":
                rospy.loginfo("Mission Complete")
                break

            self.rate.sleep()


if __name__ == "__main__":
    try:
        node = CentralAgent()
        node.run()
    except rospy.ROSInterruptException:
        pass