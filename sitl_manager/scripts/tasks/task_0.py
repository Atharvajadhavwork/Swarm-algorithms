#!/usr/bin/env python3

import time
import rospy
import cv2
import numpy as np

from pymavlink import mavutil
from std_msgs.msg import Bool, Int32
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class Task0:

    def __init__(self, connections, vision_interface=None):

        self.conn = connections[0]
        self.bridge = CvBridge()

        # Vision Variables
        self.error_x = 0
        self.error_y = 0
        self.target_seen = False

        # Control gains
        self.k_p = 0.005

        # Mission parameters
        self.start_time = None
        self.timeout = 400
        self.climb_rate = 0.5
        self.takeoff_altitude = 3.0

        # camera preview
        rospy.Subscriber(
            "/drone1/down_camera/image_raw",
            Image,
            self.show_frame_cb
        )

        rospy.loginfo("Task0 Vision Tracking Initialized")

    # ------------------------------------------------
    # CAMERA WINDOW + TRIANGLE DETECTION
    # ------------------------------------------------

    def show_frame_cb(self, msg):

        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")

        h, w, _ = frame.shape

        center_x = w // 2
        center_y = h // 2

        cv2.line(frame, (center_x, 0), (center_x, h), (0,255,0), 1)
        cv2.line(frame, (0, center_y), (w, center_y), (0,255,0), 1)

        # ------------------------------
        # TRIANGLE DETECTION
        # ------------------------------

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray,(5,5),0)

        edges = cv2.Canny(blur,50,150)

        contours,_ = cv2.findContours(
            edges,
            cv2.RETR_TREE,
            cv2.CHAIN_APPROX_SIMPLE
        )

        for cnt in contours:

            approx = cv2.approxPolyDP(
                cnt,
                0.04 * cv2.arcLength(cnt,True),
                True
            )

            area = cv2.contourArea(cnt)

            # PERFECT TRIANGLE CONDITION
            if len(approx) == 3 and area > 800:

                cv2.drawContours(frame,[approx],0,(0,0,255),3)

                M = cv2.moments(cnt)

                if M["m00"] != 0:

                    cx = int(M["m10"]/M["m00"])
                    cy = int(M["m01"]/M["m00"])

                    cv2.circle(frame,(cx,cy),6,(255,0,0),-1)

                    # check if triangle is centered
                    if abs(cx-center_x) < 60 and abs(cy-center_y) < 60:

                        self.target_seen = True

                        rospy.loginfo_throttle(
                            1,
                            "🔺 PERFECT TRIANGLE DETECTED"
                        )

        cv2.imshow("Drone Vision Feed", frame)
        cv2.waitKey(1)

    # ------------------------------------------------
    # MAIN EXECUTION
    # ------------------------------------------------

    def execute(self):

        if self.start_time is None:

            self.start_time = time.time()

            rospy.loginfo("Task0: Starting takeoff")

            self.controlled_takeoff(self.takeoff_altitude)

            return "RUNNING"

        if time.time() - self.start_time > self.timeout:

            rospy.logerr("Task0 TIMEOUT")

            return "FAIL"

        # --------------------------------
        # STOP CONDITION
        # --------------------------------

        if self.target_seen:

            rospy.loginfo_throttle(
                1,
                "🔺 TRIANGLE FOUND → HOLDING POSITION"
            )

            self.hold_position()

            return "SUCCESS"

        # --------------------------------
        # CLIMB + CENTER
        # --------------------------------

        self.climb_and_center()

        return "RUNNING"

    # ------------------------------------------------
    # CLIMB + CENTERING
    # ------------------------------------------------

    def climb_and_center(self):

        vz = -self.climb_rate

        vx = -self.error_y * self.k_p
        vy = self.error_x * self.k_p

        vx = max(min(vx, 0.5), -0.5)
        vy = max(min(vy, 0.5), -0.5)

        rospy.loginfo_throttle(
            1,
            f"Velocity Command → vx:{vx:.2f} vy:{vy:.2f} vz:{vz:.2f}"
        )

        self.conn.mav.set_position_target_local_ned_send(
            0,
            self.conn.target_system,
            self.conn.target_component,
            mavutil.mavlink.MAV_FRAME_BODY_NED,
            0b0000111111000111,
            0,0,0,
            vx,vy,vz,
            0,0,0,
            0,0
        )

    # ------------------------------------------------
    # TAKEOFF
    # ------------------------------------------------

    def controlled_takeoff(self, altitude):

        rospy.loginfo("Ensuring GUIDED mode")

        self.conn.set_mode("GUIDED")

        time.sleep(1)

        rospy.loginfo("Arming drone")

        while True:

            self.conn.arducopter_arm()

            hb = self.conn.recv_match(type='HEARTBEAT', blocking=True)

            if hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                rospy.loginfo("Arm confirmed")
                break

            rospy.logwarn("Arm rejected, retrying")

            time.sleep(1)

        rospy.loginfo("Sending takeoff command")

        self.conn.mav.command_long_send(
            self.conn.target_system,
            self.conn.target_component,
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            0,
            0,0,0,0,0,0,
            altitude
        )

        while True:

            msg = self.conn.recv_match(
                type='GLOBAL_POSITION_INT',
                blocking=True
            )

            alt = msg.relative_alt / 1000.0

            rospy.loginfo(f"Altitude: {alt:.2f}")

            if alt >= altitude - 0.3:
                rospy.loginfo("Takeoff complete")
                break

    # ------------------------------------------------
    # HOLD POSITION
    # ------------------------------------------------

    def hold_position(self):

        self.conn.mav.set_position_target_local_ned_send(
            0,
            self.conn.target_system,
            self.conn.target_component,
            mavutil.mavlink.MAV_FRAME_BODY_NED,
            0b0000111111000111,
            0,0,0,
            0,0,0,
            0,0,0,
            0,0
        )