#!/usr/bin/env python3

import rospy
from std_msgs.msg import String, Bool
from geometry_msgs.msg import Point


class CommunicationManager:

    def __init__(self):

        # =========================
        # SUBSCRIBERS
        # =========================

        rospy.Subscriber("/drone2/plastic_detection",
                         Point,
                         self._plastic_callback)

        rospy.Subscriber("/drone4/human_detected",
                         Bool,
                         self._human_callback)

        # =========================
        # PUBLISHERS
        # =========================

        self.arm_pub = rospy.Publisher(
            "/drone2/arm",
            Bool,
            queue_size=10
        )

        self.path_pub = rospy.Publisher(
            "/drone2/set_path",
            Point,
            queue_size=10
        )

        self.safe_wp_pub = rospy.Publisher(
            "/drone4/set_safe_waypoint",
            Point,
            queue_size=10
        )

        # =========================
        # INTERNAL DATA
        # =========================

        self.detected_plastic_points = []
        self.human_detected = False

        rospy.loginfo("Communication Manager Initialized")

    # =========================
    # CALLBACKS
    # =========================

    def _plastic_callback(self, msg):
        rospy.loginfo(f"Plastic detected at: {msg.x}, {msg.y}")
        self.detected_plastic_points.append((msg.x, msg.y))

    def _human_callback(self, msg):
        self.human_detected = msg.data
        if self.human_detected:
            rospy.logwarn("Human detected near Drone-4")

    # =========================
    # COMMAND FUNCTIONS
    # =========================

    def arm_gpr_drone(self):
        self.arm_pub.publish(True)
        rospy.loginfo("Arm command sent to Drone-2")

    def send_scan_waypoint(self, x, y):
        point = Point()
        point.x = x
        point.y = y
        point.z = 0.0
        self.path_pub.publish(point)

    def send_safe_waypoint(self, x, y):
        point = Point()
        point.x = x
        point.y = y
        point.z = 0.0
        self.safe_wp_pub.publish(point)
