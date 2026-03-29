#!/usr/bin/env python3

import rospy
from std_msgs.msg import String

# Import your pipeline
import sys
import os

VOICE_PATH = os.path.join(
    os.path.dirname(__file__),
    "Robofest_complete-stack (2)",
    "Robofest_complete-stack"
)

sys.path.append(VOICE_PATH)

from main_pipeline import run_voice_pipeline   # adjust if needed


class VoiceNode:

    def __init__(self):
        rospy.init_node("voice_node")

        self.intent_pub = rospy.Publisher(
            "/drone1/voice_intent",
            String,
            queue_size=10
        )

        rospy.loginfo("Voice Node Ready")

    def publish_intent(self, intent):
        self.intent_pub.publish(intent)
        rospy.loginfo(f"VOICE INTENT -> {intent}")

    def run(self):
        while not rospy.is_shutdown():
            intent = run_voice_pipeline()  # must return intent
            if intent:
                self.publish_intent(intent)


if __name__ == "__main__":
    node = VoiceNode()
    node.run()
