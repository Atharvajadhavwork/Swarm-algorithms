#!/usr/bin/env python3

import rospy
import math
from std_msgs.msg import Bool, Float32
from geometry_msgs.msg import Point


class Drone4Safe:

    def __init__(self):

        rospy.init_node("drone4_safe_drone")

        # =========================
        # PARAMETERS
        # =========================

        self.reach_threshold = 0.5  # meters

        # =========================
        # INTERNAL STATE
        # =========================

        self.current_position = (0, 0)
        self.target_waypoint = None
        self.human_detected = False
        self.battery = 100.0

        # =========================
        # SUBSCRIBERS
        # =========================

        rospy.Subscriber("/drone4/set_safe_waypoint",
                         Point,
                         self._waypoint_callback)

        rospy.Subscriber("/drone4/human_detected",
                         Bool,
                         self._human_callback)

        # =========================
        # PUBLISHERS
        # =========================

        self.status_pub = rospy.Publisher(
            "/drone4/waypoint_reached",
            Bool,
            queue_size=10
        )

        self.position_pub = rospy.Publisher(
            "/drone4/current_position",
            Point,
            queue_size=10
        )

        self.heartbeat_pub = rospy.Publisher(
            "/drone4/heartbeat",
            Bool,
            queue_size=10
        )

        self.battery_pub = rospy.Publisher(
            "/drone4/battery",
            Float32,
            queue_size=10
        )

        self.rate = rospy.Rate(5)

        rospy.loginfo("Drone-4 Safe Drone Ready")

    # =========================
    # CALLBACKS
    # =========================

    def _waypoint_callback(self, msg):
        self.target_waypoint = (msg.x, msg.y)
        rospy.loginfo(f"New safe waypoint received: {self.target_waypoint}")

    def _human_callback(self, msg):
        self.human_detected = msg.data
        if self.human_detected:
            rospy.logwarn("Human detected! Holding position.")

    # =========================
    # MOVEMENT LOGIC
    # =========================

    def _move_towards_waypoint(self):

        if self.target_waypoint is None:
            return

        if self.human_detected:
            return  # hover (do nothing)

        tx, ty = self.target_waypoint
        cx, cy = self.current_position

        dx = tx - cx
        dy = ty - cy

        distance = math.sqrt(dx * dx + dy * dy)

        if distance < self.reach_threshold:
            rospy.loginfo("Waypoint reached")
            self.status_pub.publish(True)
            self.target_waypoint = None
            return

        # Simple movement simulation (step toward target)
        step_size = 0.5

        if distance > 0:
            cx += step_size * (dx / distance)
            cy += step_size * (dy / distance)

        self.current_position = (cx, cy)

        pos_msg = Point()
        pos_msg.x = cx
        pos_msg.y = cy
        pos_msg.z = 0.0

        self.position_pub.publish(pos_msg)

    # =========================
    # STATUS
    # =========================

    def _publish_heartbeat(self):
        self.heartbeat_pub.publish(True)

    def _publish_battery(self):
        self.battery -= 0.05
        self.battery_pub.publish(self.battery)

    # =========================
    # MAIN LOOP
    # =========================

    def run(self):

        while not rospy.is_shutdown():
            self._move_towards_waypoint()
            self._publish_heartbeat()
            self._publish_battery()
            self.rate.sleep()


if __name__ == "__main__":
    try:
        node = Drone4Safe()
        node.run()
    except rospy.ROSInterruptException:
        pass
