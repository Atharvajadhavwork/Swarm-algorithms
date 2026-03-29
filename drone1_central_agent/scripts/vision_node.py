#!/usr/bin/env python3

import rospy
import cv2
import numpy as np

from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, Int32

class RectangleDetector:

    def __init__(self):
        rospy.init_node("drone1_vision")
        self.bridge = CvBridge()

        # Publishers
        self.rect_pub = rospy.Publisher("/drone1/rectangle_detected", Bool, queue_size=1)
        self.error_x_pub = rospy.Publisher("/drone1/error_x", Int32, queue_size=1)
        self.error_y_pub = rospy.Publisher("/drone1/error_y", Int32, queue_size=1)

        # Subscriber
        rospy.Subscriber(
            "/drone1/down_camera/image_raw",
            Image,
            self.image_callback
        )

        # Detection stability
        self.detect_counter = 0
        self.detect_threshold = 5  # Must be seen for 5 frames to confirm

        rospy.loginfo("Drone1 Vision System: Advanced Geometric Mode Initialized")

    def get_cosine_angle(self, p0, p1, p2):
        """Calculates the cosine of the angle between two vectors (p1-p0 and p1-p2)."""
        v1 = p0[0] - p1[0]
        v2 = p2[0] - p1[0]
        
        # Avoid division by zero
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0:
            return 1.0
            
        return abs(np.dot(v1, v2) / (norm1 * norm2))

    def image_callback(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        height, width, _ = frame.shape
        center_x, center_y = width // 2, height // 2

        # UI: Center Crosshair
        cv2.line(frame, (center_x, 0), (center_x, height), (255, 255, 255), 1)
        cv2.line(frame, (0, center_y), (width, center_y), (255, 255, 255), 1)

        # Image Pre-processing
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blur, 50, 150)

        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        rectangle_detected = False
        error_x, error_y = 0, 0

        for cnt in contours:
            area = cv2.contourArea(cnt)
            # Area filter: Ignore tiny specks and very large noise
            if area < 2000:
                continue

            # 1. Shape Approximation
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)

            # 2. Quadrilateral Check & Convexity
            # Real rectangles are always convex (no internal angles > 180)
            if len(approx) == 4 and cv2.isContourConvex(approx):
                
                # 3. Orthogonality Check (Right Angle Verification)
                max_cos = 0
                for j in range(2, 5):
                    cosine = self.get_cosine_angle(approx[j % 4], approx[j - 2], approx[j - 1])
                    max_cos = max(max_cos, cosine)

                # cos(90 deg) = 0. We allow a tolerance up to ~72 deg (0.3)
                if max_cos < 0.3:
                    
                    # 4. Solidity Check
                    # Compare contour area to its rotated bounding box area
                    rect = cv2.minAreaRect(cnt)
                    box_pts = cv2.boxPoints(rect)
                    box_area = rect[1][0] * rect[1][1]
                    solidity = area / float(box_area) if box_area > 0 else 0

                    if solidity > 0.8:
                        rectangle_detected = True
                        
                        # Visual: Draw Perfect Rectangle in Green
                        cv2.drawContours(frame, [approx], -1, (0, 255, 0), 3)
                        
                        M = cv2.moments(cnt)
                        if M["m00"] != 0:
                            cx = int(M["m10"] / M["m00"])
                            cy = int(M["m01"] / M["m00"])
                            
                            # Visual: Centroid
                            cv2.circle(frame, (cx, cy), 6, (0, 0, 255), -1)
                            
                            error_x = cx - center_x
                            error_y = cy - center_y
                        break

        # Detection Stability Logic
        if rectangle_detected:
            self.detect_counter += 1
        else:
            self.detect_counter = 0

        confirmed = self.detect_counter >= self.detect_threshold

        # Publish
        self.rect_pub.publish(confirmed)
        self.error_x_pub.publish(error_x)
        self.error_y_pub.publish(error_y)

        # Visual Feedback for confirmation
        if confirmed:
            cv2.putText(frame, "STATUS: TARGET LOCKED", (20, 40), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "STATUS: SEARCHING...", (20, 40), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        cv2.imshow("Drone Vision: Advanced Detection", frame)
        cv2.waitKey(1)

if __name__ == "__main__":
    try:
        RectangleDetector()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass