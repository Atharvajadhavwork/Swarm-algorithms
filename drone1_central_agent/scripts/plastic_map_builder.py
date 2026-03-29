#!/usr/bin/env python3

import math


class PlasticMapBuilder:

    def __init__(self, safety_radius=1.5):
        """
        safety_radius: buffer around detected plastic (meters)
        """

        self.plastic_points = []
        self.safety_radius = safety_radius

    # =========================
    # ADD DETECTION
    # =========================

    def add_detection(self, x, y):

        if not self._is_duplicate(x, y):
            self.plastic_points.append((x, y))

    # =========================
    # DUPLICATE FILTER
    # =========================

    def _is_duplicate(self, x, y, threshold=0.5):

        for px, py in self.plastic_points:
            dist = math.sqrt((px - x) ** 2 + (py - y) ** 2)
            if dist < threshold:
                return True

        return False

    # =========================
    # OBSTACLE ZONES
    # =========================

    def get_obstacle_zones(self):
        """
        Returns list of circular obstacle zones
        Each obstacle = (x, y, radius)
        """

        obstacles = []

        for x, y in self.plastic_points:
            obstacles.append((x, y, self.safety_radius))

        return obstacles

    # =========================
    # DEBUG
    # =========================

    def get_total_detections(self):
        return len(self.plastic_points)
