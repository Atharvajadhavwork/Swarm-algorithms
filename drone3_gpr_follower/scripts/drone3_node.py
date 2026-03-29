#!/usr/bin/env python3

import rospy
from std_msgs.msg import Bool, Float32
from geometry_msgs.msg import Point


class Drone3Follower:

    def __init__(self):

        rospy.init_node("drone3_gpr_follower")

        # =========================
        # PARAMETERS
        # =========================

        self.offset_x = 0.0
        self.offset_y = -1.5   # 1.5m behind leader

        # =========================
        # INTERNAL STATE
        # =========================

        self.follow_enabled = False
        self.leader_position = (0, 0)
        self.current_position = (0, 0)
        self.battery = 100.0

        # =========================
        # SUBSCRIBERS
        # =========================

        rospy.Subscriber("/drone3/follow_enable",
                         Bool,
                         self._follow_callback)

        rospy.Subscriber("/drone2/current_position",
                         Point,
                         self._leader_position_callback)

        # =========================
        # PUBLISHERS
        # =========================

        self.position_pub = rospy.Publisher(
            "/drone3/current_position",
            Point,
            queue_size=10
        )

        self.heartbeat_pub = rospy.Publisher(
            "/drone3/heartbeat",
            Bool,
            queue_size=10
        )

        self.battery_pub = rospy.Publisher(
            "/drone3/battery",
            Float32,
            queue_size=10
        )

        self.rate = rospy.Rate(5)

        rospy.loginfo("Drone-3 Follower Ready")

    # =========================
    # CALLBACKS
    # =========================

    def _follow_callback(self, msg):
        self.follow_enabled = msg.data
        rospy.loginfo(f"Follow mode: {self.follow_enabled}")

    def _leader_position_callback(self, msg):
        self.leader_position = (msg.x, msg.y)

    # =========================
    # FOLLOW LOGIC
    # =========================

    def _update_position(self):

        if not self.follow_enabled:
            return

        target_x = self.leader_position[0] + self.offset_x
        target_y = self.leader_position[1] + self.offset_y

        self.current_position = (target_x, target_y)

        rospy.loginfo_throttle(
            3,
            f"Following leader → Position: {self.current_position}"
        )

        point = Point()
        point.x = target_x
        point.y = target_y
        point.z = 0.0

        self.position_pub.publish(point)

    # =========================
    # STATUS PUBLISH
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
            self._update_position()
            self._publish_heartbeat()
            self._publish_battery()
            self.rate.sleep()


if __name__ == "__main__":
    try:
        node = Drone3Follower()
        node.run()
    except rospy.ROSInterruptException:
        pass
