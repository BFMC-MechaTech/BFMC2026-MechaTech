import numpy as np

class Cluster:
    def __init__(self, start_peak):
        self.points = [start_peak]
        self.skip_count = 0
        self.active = True

    def add_point(self, peak):
        self.points.append(peak)
        self.skip_count = 0

    def calculate_centroid(self) -> int:
        sum_x = sum(point[1] for point in self.points)
        centroid = sum_x / len(self.points)
        return round(centroid)

    def calculate_level(self) -> int:
        sum_y = sum(point[0] for point in self.points)
        level = sum_y / len(self.points)
        return round(level)

    def calculate_inclination(self) -> int:
        y, x = zip(*self.points)
        x = np.array(x)
        y = np.array(y)
        slope, _ = np.polyfit(x, y, 1)
        return round(np.degrees(np.arctan(slope)))

    def __len__(self) -> int:
        return len(self.points)