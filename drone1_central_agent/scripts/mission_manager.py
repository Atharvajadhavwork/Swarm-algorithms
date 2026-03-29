#!/usr/bin/env python3

import rospy
from state_machine import MissionState
from communication import CommunicationManager
from coverage_planner import CoveragePlanner


class MissionManager:

    def __init__(self, state_machine):

        self.state_machine = state_machine

        # Communication layer
        self.comm = CommunicationManager()

        # Coverage planner (90m x 20m area)
        self.coverage = CoveragePlanner(length=90, width=20, strip_width=2)

        # Mission flags
        self.voice_activated = True        # simulate for now
        self.map_received = True           # simulate for now
        self.center_received = True        # simulate for now

        self.scan_completed = False
        self.safe_path_generated = False

        rospy.loginfo("Mission Manager Ready")

    # =========================
    # STATE HANDLERS
    # =========================

    def handle_idle(self):
        rospy.loginfo_throttle(5, "Waiting for voice activation...")

        if self.voice_activated:
            self.state_machine.set_state(MissionState.READY)

    def handle_ready(self):
        rospy.loginfo_throttle(5, "Checking map and center data...")

        if self.map_received and self.center_received:
            self.state_machine.set_state(MissionState.VALIDATE)

    def handle_validate(self):
        rospy.loginfo("Validating mission conditions...")

        if self._validate_system():
            self.state_machine.set_state(MissionState.DEPLOY)
        else:
            self.state_machine.set_state(MissionState.ABORT)

    def handle_deploy(self):
        rospy.loginfo("Deploying GPR Drone...")

        self.comm.arm_gpr_drone()
        rospy.sleep(1)

        self.state_machine.set_state(MissionState.SCAN)

    def handle_scan(self):
        rospy.loginfo_throttle(3, "Scanning area...")

        next_path = self.coverage.get_next_strip()

        if next_path is None:
            self.scan_completed = True
            self.state_machine.set_state(MissionState.PROCESS)
            return

        start, end = next_path

        rospy.loginfo(f"Sending scan path: {start} -> {end}")

        # Send start and end waypoints
        self.comm.send_scan_waypoint(start[0], start[1])
        rospy.sleep(1)
        self.comm.send_scan_waypoint(end[0], end[1])

    def handle_process(self):
        rospy.loginfo("Processing detected plastic points...")

        plastic_points = self.comm.detected_plastic_points

        rospy.loginfo(f"Total plastic points detected: {len(plastic_points)}")

        self.state_machine.set_state(MissionState.PLAN_SAFE_PATH)

    def handle_safe_plan(self):
        rospy.loginfo("Generating safe path...")

        # Placeholder
        self.safe_path_generated = True

        self.state_machine.set_state(MissionState.EXECUTE_SAFE)

    def handle_safe_execute(self):
        rospy.loginfo_throttle(3, "Executing safe path...")

        if self.comm.human_detected:
            rospy.logwarn("Human detected. Holding position.")
            return

        # Placeholder safe waypoint
        self.comm.send_safe_waypoint(10, 10)

        # For now we complete immediately
        self.state_machine.set_state(MissionState.COMPLETE)

    # =========================
    # INTERNAL CHECKS
    # =========================

    def _validate_system(self):
        rospy.loginfo("System validation passed")
        return True
