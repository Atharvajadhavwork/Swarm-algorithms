#!/usr/bin/env python3

import rospy
import cv2
import math
import numpy as np

from cv_bridge import CvBridge, CvBridgeError
from sensor_msgs.msg import Image
from std_msgs.msg import Bool


class GPRAnchorNode:

    def __init__(self):

        rospy.init_node("gpr_anchor_vision")

        # ----- CONFIG -----
        self.LENGTH = 90.0
        self.WIDTH = 20.0
        self.FIELD_HEADING = 45.0

        # ----- STATE -----
        self.bridge = CvBridge()
        self.target_locked = False
        self.screen_corners = []

        # ----- PUBLISHERS -----
        self.detect_pub = rospy.Publisher(
            "/gpr_anchor/triangle_detected",
            Bool,
            queue_size=10
        )

        # ----- SUBSCRIBER -----
        rospy.Subscriber(
            "/drone1/down_camera/image_raw",
            Image,
            self.image_cb
        )

        rospy.loginfo("GPR Anchor Vision Node Started")

    # ------------------------------------------------

    def calculate_screen_projection(self, width, height):

        fov_rad = math.radians(60.0)

        visible_ground_width = 2.0 * 75 * math.tan(fov_rad / 2.0)

        ppm = width / visible_ground_width

        local_corners = [
            (-self.WIDTH/2, self.LENGTH/2),
            (self.WIDTH/2, self.LENGTH/2),
            (self.WIDTH/2, -self.LENGTH/2),
            (-self.WIDTH/2, -self.LENGTH/2)
        ]

        self.screen_corners = []

        cx = width // 2
        cy = height // 2

        for x, y in local_corners:

            px = int(cx + (x * ppm))
            py = int(cy - (y * ppm))

            self.screen_corners.append((px, py))

    # ------------------------------------------------

    def image_cb(self, msg):

        rospy.loginfo_throttle(5, "Receiving camera frames")

        try:
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except CvBridgeError as e:
            rospy.logerr(e)
            return

        height, width, _ = frame.shape

        frame_center_x = width // 2
        frame_center_y = height // 2

        # Draw center cross
        cv2.drawMarker(
            frame,
            (frame_center_x, frame_center_y),
            (0,0,255),
            cv2.MARKER_CROSS,
            20,
            2
        )

        # ---------------------------------------
        # DRAW AR GRID IF LOCKED
        # ---------------------------------------

        if self.target_locked:

            self.calculate_screen_projection(width, height)

            if len(self.screen_corners) == 4:

                pts = np.array(self.screen_corners, np.int32)
                pts = pts.reshape((-1,1,2))

                cv2.polylines(frame,[pts],True,(0,255,255),3)

                cv2.putText(
                    frame,
                    "GPR FIELD LOCKED",
                    (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0,255,0),
                    2
                )

        # ---------------------------------------
        # TRIANGLE DETECTION (YOUR ML LOGIC)
        # ---------------------------------------

        else:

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

                if len(approx) == 3 and cv2.contourArea(cnt) > 500:

                    M = cv2.moments(cnt)

                    if M["m00"] != 0:

                        cx = int(M["m10"]/M["m00"])
                        cy = int(M["m01"]/M["m00"])

                        cv2.drawContours(frame,[approx],0,(0,255,0),3)

                        cv2.circle(frame,(cx,cy),5,(255,0,0),-1)

                        if abs(cx-frame_center_x) < 50 and abs(cy-frame_center_y) < 50:

                            rospy.loginfo("TRIANGLE LOCKED")

                            self.target_locked = True

                            self.detect_pub.publish(True)

                            break

        cv2.imshow("GPR Anchor Vision", frame)

        cv2.waitKey(1)


# ------------------------------------------------

if __name__ == "__main__":

    try:

        node = GPRAnchorNode()

        rospy.spin()

    except rospy.ROSInterruptException:

        cv2.destroyAllWindows()