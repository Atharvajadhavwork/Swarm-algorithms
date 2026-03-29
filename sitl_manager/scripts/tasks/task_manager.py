#!/usr/bin/env python3

import rospy
from task_0 import Task0


class TaskManager:

    def __init__(self, connections, vision_interface):

        self.connections = connections
        self.vision = vision_interface

        self.current_task = None
        self.mission_active = False

    # -----------------------------------------
    # Start Mission (Triggered by Voice)
    # -----------------------------------------

    def start_mission(self):

        if self.mission_active:
            return

        rospy.loginfo("TaskManager: Starting Task 0")

        self.current_task = Task0(self.connections, self.vision)
        self.mission_active = True

    # -----------------------------------------
    # Main Update Loop (Called from SITLManager)
    # -----------------------------------------

    def update(self):

        if not self.mission_active:
            return "IDLE"

        if self.current_task is None:
            return "MISSION_COMPLETE"

        status = self.current_task.execute()

        if status == "RUNNING":
            return "RUNNING"

        if status == "SUCCESS":
            rospy.loginfo("Task 0 Completed Successfully")
            self.current_task = None
            return "MISSION_COMPLETE"

        if status == "FAIL":
            rospy.logerr("Task 0 Failed")
            self.current_task = None
            self.mission_active = False
            return "FAIL"

        return "RUNNING"