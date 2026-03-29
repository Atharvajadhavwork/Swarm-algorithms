#!/usr/bin/env python3


class CoveragePlanner:

    def __init__(self, length, width, strip_width):

        """
        length: 90m (X direction)
        width: 20m (Y direction)
        strip_width: scan width of GPR (e.g., 2m)
        """

        self.length = length
        self.width = width
        self.strip_width = strip_width

        self.current_strip = 0
        self.total_strips = int(self.width / self.strip_width)

        self.forward_direction = True  # alternating direction

    # =========================
    # MAIN FUNCTION
    # =========================

    def get_next_strip(self):

        if self.current_strip >= self.total_strips:
            return None

        y = self.current_strip * self.strip_width

        if self.forward_direction:
            start = (0, y)
            end = (self.length, y)
        else:
            start = (self.length, y)
            end = (0, y)

        # Alternate direction
        self.forward_direction = not self.forward_direction

        self.current_strip += 1

        return start, end
