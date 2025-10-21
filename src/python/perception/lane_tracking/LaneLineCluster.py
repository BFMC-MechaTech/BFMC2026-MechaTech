import numpy as np

class Cluster:
    CENTROID_REL_POINTS_AMT = 0.65

    def __init__(self, start_peak):
        self.points = [start_peak]
        self.skip_count = 0
        self.skips = 0
        self.active = True
        self.verify_val = None

    def add_point(self, peak):
        self.points.append(peak)
        self.skip_count = 0
        self.skips -= 1

    def calculate_centroid(self) -> int:
        imp_points_amt = max(1, int(self.__len__() * self.CENTROID_REL_POINTS_AMT))
        imp_points = self.points[-imp_points_amt:]
        sum_x = sum(point[0] for point in imp_points)
        centroid = sum_x / len(imp_points)
        return round(centroid)

    def calculate_endpoints_slope(self) -> int:
        height = self.points[-1][1] - self.points[0][1]
        width = self.points[-1][0] - self.points[0][0]
        return round(np.degrees(np.arctan(width / height)))

    def __len__(self) -> int:
        return len(self.points)