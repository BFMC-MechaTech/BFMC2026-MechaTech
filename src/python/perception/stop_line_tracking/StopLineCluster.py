import numpy as np

class Cluster:
    DIRECTION_INFLUENCE_THRES = 3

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

    def calculate_ybase_direction(self) -> int:
        if self.__len__() > self.DIRECTION_INFLUENCE_THRES:
            height = self.points[0][0] - self.points[-1][0]
            return np.sign(height)
        return 0

    def __len__(self) -> int:
        return len(self.points)