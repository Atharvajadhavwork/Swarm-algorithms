#!/usr/bin/env python3

import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
sys.path.append(os.path.join(current_dir, "tasks"))

import rospy
import subprocess
import time
from pymavlink import mavutil
from std_msgs.msg import Bool, Int32

from task_manager import TaskManager


class SITLManager:

    def __init__(self):

        rospy.init_node("sitl_manager")
        rospy.loginfo("Launching Gazebo...")

        # -----------------------------
        # Launch Gazebo
        # -----------------------------
        self.gazebo = subprocess.Popen([
            "roslaunch",
            "gazebo_ros",
            "empty_world.launch",
            "world_name:=/home/atharva/ardupilot_gazebo/worlds/iris_arducopter_runway.world"
        ])

        time.sleep(10)

        # -----------------------------
        # Vision variables
        # -----------------------------
        self.rectangle_detected = False
        self.error_x = 0
        self.error_y = 0
        self.mission_started = False

        rospy.Subscriber("/drone1/rectangle_detected", Bool, self.detection_callback)
        rospy.Subscriber("/drone1/error_x", Int32, self.error_x_callback)
        rospy.Subscriber("/drone1/error_y", Int32, self.error_y_callback)
        rospy.Subscriber("/mission_trigger", Bool, self.trigger_callback)

        # -----------------------------
        # Start SITL drones
        # -----------------------------
        self.sitl_processes = []
        self.connections = []

        for i in range(4):

            rospy.loginfo(f"Starting Drone {i+1} SITL")

            proc = subprocess.Popen([
                "sim_vehicle.py",
                "-v", "ArduCopter",
                "-f", "gazebo-iris",
                "--console",
                f"-I{i}"
            ])

            self.sitl_processes.append(proc)
            time.sleep(12)

            # Correct MAVLink connection
            conn = mavutil.mavlink_connection(
                f"udp:127.0.0.1:{14550 + i*10}",
                source_system=255
            )

            conn.wait_heartbeat()
            rospy.loginfo(f"Drone {i+1} MAVLink Connected")

            self.connections.append(conn)

        # -----------------------------
        # Initialize drones
        # -----------------------------
        self.initialize_drones()

        # -----------------------------
        # Task Manager
        # -----------------------------
        self.task_manager = TaskManager(self.connections, self)

        rospy.loginfo("SITL Manager Ready")

    # -------------------------------------------------
    # Callbacks
    # -------------------------------------------------

    def detection_callback(self, msg):
        self.rectangle_detected = msg.data

    def error_x_callback(self, msg):
        self.error_x = msg.data

    def error_y_callback(self, msg):
        self.error_y = msg.data

    def trigger_callback(self, msg):
        if msg.data and not self.mission_started:
            rospy.loginfo("Mission Trigger Received")
            self.mission_started = True
            self.task_manager.start_mission()

    # -------------------------------------------------
    # Drone Initialization
    # -------------------------------------------------

    def initialize_drones(self):

        for i, conn in enumerate(self.connections):

            rospy.loginfo(f"Initializing Drone {i+1}")

            conn.wait_heartbeat()

            # ---------------------
            # PARAM FETCH
            # ---------------------
            rospy.loginfo(f"Drone {i+1}: Fetching parameters...")
            conn.mav.param_request_list_send(
                conn.target_system,
                conn.target_component
            )

            while True:
                msg = conn.recv_match(type='PARAM_VALUE', blocking=True, timeout=2)
                if not msg or msg.param_index + 1 >= msg.param_count:
                    break

            rospy.loginfo(f"Drone {i+1}: Parameters loaded")

            # ---------------------
            # SET GUIDED MODE
            # ---------------------
            rospy.loginfo(f"Drone {i+1}: Setting GUIDED mode")

            while True:
                conn.set_mode("GUIDED")
                hb = conn.recv_match(type='HEARTBEAT', blocking=True)
                if hb.custom_mode == conn.mode_mapping()["GUIDED"]:
                    rospy.loginfo(f"Drone {i+1}: GUIDED confirmed")
                    break
                time.sleep(0.5)

            # ---------------------
            # ARM WITH CONFIRMATION
            # ---------------------
            rospy.loginfo(f"Drone {i+1}: Arming drone")

            while True:
                conn.arducopter_arm()
                time.sleep(1)
                hb = conn.recv_match(type='HEARTBEAT', blocking=True)

                if hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                    rospy.loginfo(f"Drone {i+1}: Arm confirmed")
                    break

                rospy.logwarn(f"Drone {i+1}: Arm rejected, retrying...")
                time.sleep(1)

            time.sleep(3)

            # ---------------------
            # MICRO TAKEOFF TEST
            # ---------------------
            rospy.loginfo(f"Drone {i+1}: Preparing takeoff test")

            # 1 Ensure GUIDED mode again
            conn.set_mode("GUIDED")
            time.sleep(1)

            # 2 Ensure armed
            rospy.loginfo(f"Drone {i+1}: Ensuring drone is armed")

            while True:
                conn.arducopter_arm()
                time.sleep(1)

                hb = conn.recv_match(type='HEARTBEAT', blocking=True)
                if hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED:
                    rospy.loginfo(f"Drone {i+1}: Arm confirmed before takeoff")
                    break

                rospy.logwarn(f"Drone {i+1}: Arm rejected before takeoff, retrying...")

            # 3 Send TAKEOFF
            rospy.loginfo(f"Drone {i+1}: Sending TAKEOFF command (1.5m)")

            conn.mav.command_long_send(
                conn.target_system,
                conn.target_component,
                mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
                0,
                0, 0, 0, 0, 0, 0,
                1.5
            )

            # 4 Monitor altitude
            lift_success = False
            start_time = time.time()

            while time.time() - start_time < 10:

                msg = conn.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
                alt = msg.relative_alt / 1000.0

                rospy.loginfo(f"Drone {i+1} Altitude: {alt:.2f} m")

                if alt > 1.0:
                    lift_success = True
                    break

            if lift_success:
                rospy.loginfo(f"Drone {i+1}: Lift test PASSED")
            else:
                rospy.logerr(f"Drone {i+1}: Lift test FAILED")

            # 5 Land
            rospy.loginfo(f"Drone {i+1}: Landing after test")

            conn.mav.command_long_send(
                conn.target_system,
                conn.target_component,
                mavutil.mavlink.MAV_CMD_NAV_LAND,
                0, 0, 0, 0, 0, 0, 0, 0
            )

            time.sleep(6)

    # -------------------------------------------------
    # Emergency Landing
    # -------------------------------------------------

    def land_all(self):

        rospy.logwarn("Landing all drones")

        for conn in self.connections:
            conn.mav.command_long_send(
                conn.target_system,
                conn.target_component,
                mavutil.mavlink.MAV_CMD_NAV_LAND,
                0, 0, 0, 0, 0, 0, 0, 0
            )

    # -------------------------------------------------
    # Main Loop
    # -------------------------------------------------

    def spin(self):

        rate = rospy.Rate(5)

        while not rospy.is_shutdown():

            if self.mission_started:

                status = self.task_manager.update()

                if status == "FAIL":
                    self.land_all()
                    break

                if status == "MISSION_COMPLETE":
                    rospy.loginfo("Mission Complete")
                    break

            else:
                rospy.loginfo_throttle(10, "Waiting for voice trigger...")

            rate.sleep()


if __name__ == "__main__":
    try:
        node = SITLManager()
        node.spin()
    except rospy.ROSInterruptException:
        pass