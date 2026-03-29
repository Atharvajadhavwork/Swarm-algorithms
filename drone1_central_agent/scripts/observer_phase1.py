#!/usr/bin/env python3

import rospy
import cv2
import json
import math
import threading

from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from pymavlink import mavutil


ALT = 12.5
PAPER_JSON = "/tmp/paper_plan.json"
OUTPUT_JSON = "/tmp/phase1_validated.json"


class ObserverPhase1:

    def __init__(self):

        rospy.init_node("observer_phase1")

        rospy.loginfo("Observer starting...")

        self.bridge = CvBridge()
        self.frame = None

        rospy.Subscriber(
            "/drone1/down_camera/image_raw",
            Image,
            self.camera_callback,
            queue_size=1
        )

        rospy.loginfo("Connecting MAVLink")

        self.mav = mavutil.mavlink_connection("udp:127.0.0.1:14550")
        self.mav.wait_heartbeat()

        rospy.loginfo("Connected to drone")

        with open(PAPER_JSON) as f:
            self.paper = json.load(f)

        self.path = self.paper["safe_path_phases"]["Phase 1 (0-25m)"]

        # position targets
        self.target_x = 0
        self.target_y = 0
        self.target_z = 0

        self.start_setpoint_stream()

    # ---------------------------------------------------

    def camera_callback(self, msg):

        self.frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")

        rospy.loginfo_once("Camera frame received")

    # ---------------------------------------------------

    def start_setpoint_stream(self):

        def stream():

            rate = rospy.Rate(20)

            while not rospy.is_shutdown():

                self.mav.mav.set_position_target_local_ned_send(
                    0,
                    self.mav.target_system,
                    self.mav.target_component,
                    mavutil.mavlink.MAV_FRAME_LOCAL_NED,
                    0b0000111111111000,
                    self.target_x,
                    self.target_y,
                    -self.target_z,
                    0,0,0,
                    0,0,0,
                    0,0
                )

                rate.sleep()

        thread = threading.Thread(target=stream)
        thread.daemon = True
        thread.start()

    # ---------------------------------------------------

    def send_initial_setpoints(self):

        rospy.loginfo("Sending initial setpoints")

        for _ in range(50):

            self.mav.mav.set_position_target_local_ned_send(
                0,
                self.mav.target_system,
                self.mav.target_component,
                mavutil.mavlink.MAV_FRAME_LOCAL_NED,
                0b0000111111111000,
                0,0,0,
                0,0,0,
                0,0,0,
                0,0
            )

            rospy.sleep(0.05)

    # ---------------------------------------------------

    def set_guided(self):

        rospy.loginfo("Setting GUIDED mode")

        mode_id = self.mav.mode_mapping()['GUIDED']

        self.mav.mav.set_mode_send(
            self.mav.target_system,
            mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
            mode_id
        )

        rospy.sleep(3)

    # ---------------------------------------------------

    def arm(self):

        rospy.loginfo("Arming drone")

        self.mav.arducopter_arm()
        self.mav.motors_armed_wait()

        rospy.loginfo("Drone armed")

    # ---------------------------------------------------

    def takeoff(self):

        rospy.loginfo("Ascending")

        self.target_z = ALT

        rospy.sleep(10)

    # ---------------------------------------------------

    def move_to(self, x, y):

        rospy.loginfo(f"Moving to {x}, {y}")

        self.target_x = x
        self.target_y = y

        rospy.sleep(8)

    # ---------------------------------------------------

    def wait_for_camera(self):

        rospy.loginfo("Waiting for camera frame")

        while self.frame is None and not rospy.is_shutdown():
            rospy.sleep(0.1)

    # ---------------------------------------------------

    def detect_mines(self):

        frame = self.frame.copy()

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        blur = cv2.GaussianBlur(gray,(5,5),0)

        thresh = cv2.adaptiveThreshold(
            blur,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            21,
            10
        )

        contours,_ = cv2.findContours(
            thresh,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        mines = []

        for c in contours:

            area = cv2.contourArea(c)

            if 50 < area < 600:

                x,y,w,h = cv2.boundingRect(c)

                cx = x + w/2
                cy = y + h/2

                mx = cx * (20.0/frame.shape[1])
                my = cy * (25.0/frame.shape[0])

                mines.append((mx,my))

        rospy.loginfo(f"{len(mines)} mines detected")

        return mines

    # ---------------------------------------------------

    def distance(self,a,b):

        return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2)

    # ---------------------------------------------------

    def refine_path(self,mines):

        refined = []

        for wp in self.path:

            x,y = wp

            for m in mines:

                if self.distance((x,y),m) < 1.15:

                    x = m[0] + 2
                    y = m[1] + 2

                    rospy.logwarn("Mine near waypoint adjusting path")

                    break

            refined.append((round(x,2),round(y,2)))

        return refined

    # ---------------------------------------------------

    def run(self):

        rospy.sleep(2)

        self.send_initial_setpoints()

        self.set_guided()

        self.arm()

        self.takeoff()

        self.move_to(10,12.5)

        rospy.sleep(3)

        self.wait_for_camera()

        mines = self.detect_mines()

        new_path = self.refine_path(mines)

        data = {
            "phase":1,
            "validated_path":new_path
        }

        with open(OUTPUT_JSON,"w") as f:
            json.dump(data,f)

        rospy.loginfo("Path saved")

        self.move_to(10,25)

        rospy.loginfo("Observer waiting for GPR")


if __name__ == "__main__":

    node = ObserverPhase1()
    node.run()
