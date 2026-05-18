from scipy.signal import find_peaks
from sklearn.cluster import DBSCAN
import numpy as np


class DepthDetector:
    SLICE_PER = 2
    PEAK_WIDTH = [10, 135]
    PEAK_REL_HEIGHT = 0.75
    PEAK_PERIOD = 25
    PEAK_PROMINENCE = 12

    MAX_DEPTH = 1500
    MIN_DEPTH = 200
    BIAS_SHADOW_DEPTH = 50
 
    SCAN_EPS = 12
    SCAN_MIN_SAMPLES = 3
    AVG_AGRESSION = 0.75
    OVERLAP_THRES = 0.25
    MAX_ASPECT_RATIO = 4
    IGNORE_CUT_SIZE = 20

    def __init__(self, frame_shape):
        self.__height = frame_shape[1]

    def detectDepthObjects(self, depth_frame) -> list:
        depth_gray = self.__normalizeFrame(depth_frame)
        peaks = self.__getBoundaries(depth_gray)
        clusters = self.__filterByRatio(self.__suppressOverlaps(self.__clusterBoundaries(peaks)))
        return self.__formObjects(clusters, depth_frame)

    def __normalizeFrame(self, depth_blur) -> np.ndarray:
        depth_filled = self.__prefillShadows(depth_blur)
        depth_clipped = np.clip(depth_filled, self.MIN_DEPTH, self.MAX_DEPTH)
        depth_normalized = 255 * (1 - (depth_clipped - self.MIN_DEPTH) / (self.MAX_DEPTH - self.MIN_DEPTH))
        return depth_normalized.astype(np.uint8)

    def __prefillShadows(self, depth_image) -> np.ndarray:
        filled = depth_image.copy()
        for y in range(self.__height):
            row = depth_image[y]
            valid = row[row > 0]
            if len(valid) == 0:
                avg_depth = self.MAX_DEPTH
            else:
                avg_depth = np.mean(valid) + self.BIAS_SHADOW_DEPTH
            filled[y] = np.where(row == 0, avg_depth, row)
        return filled.astype(np.uint16)

    def __getBoundaries(self, depth_gray) -> list:
        all_peaks = []
        for level in range(0, self.__height, self.SLICE_PER):
            slice = depth_gray[level]
            slice_peaks = self.__getSlicePeaks(slice, level)
            all_peaks.extend(slice_peaks)
        return all_peaks

    def __getSlicePeaks(self, slice, level) -> list:
        _, props = find_peaks(slice,
                              width=self.PEAK_WIDTH,
                              prominence=self.PEAK_PROMINENCE,
                              rel_height=self.PEAK_REL_HEIGHT,
                              distance=self.PEAK_PERIOD)

        if 'left_ips' not in props or 'right_ips' not in props:
            return []
        lefts = props['left_ips'].astype(int)
        rights = props['right_ips'].astype(int)
        return [(left, right, level) for left, right in zip(lefts, rights) if left > self.IGNORE_CUT_SIZE]

    def __clusterBoundaries(self, peaks) -> list:
        if not peaks:
            return []

        points = np.array([[left, y] for (left, _, y) in peaks])
        clustering = DBSCAN(eps=self.SCAN_EPS, min_samples=self.SCAN_MIN_SAMPLES).fit(points)

        clusters = {}
        for i, label in enumerate(clustering.labels_):
            if label == -1:
                continue
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(peaks[i])
        return list(clusters.values())

    def __suppressOverlaps(self, clusters) -> list:
        primary_clusters = []
        boxes = [(self.__getBBox(cluster), cluster) for cluster in clusters]
        for i, (box_a, cluster_a) in enumerate(boxes):
            area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
            if area_a < 1e-5:
                continue
            remove = False
            for j, (box_b, _) in enumerate(boxes):
                if i == j:
                    continue
                area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
                if area_b <= area_a:
                    continue
                intersection = self.__computeIntersectionArea(box_a, box_b)
                if intersection / area_a >= self.OVERLAP_THRES:
                    remove = True
                    break
            if not remove:
                primary_clusters.append(cluster_a)
        return primary_clusters

    def __filterByRatio(self, clusters) -> list:
        filtered_clusters = []
        for cluster in clusters:
            x1, y1, x2, y2 = self.__getBBox(cluster)
            height = y2 - y1
            if height == 0:
                continue
            ratio = (x2 - x1) / height
            if 1 / self.MAX_ASPECT_RATIO <= ratio <= self.MAX_ASPECT_RATIO:
                filtered_clusters.append(cluster)
        return filtered_clusters

    def __formObjects(self, clusters, depth_frame) -> list:
        objects = []
        for cluster in clusters:
            depths = [depth_frame[y, (left + right) // 2] for (left, right, y) in cluster]
            median_depth = (1 - self.AVG_AGRESSION) * np.mean(depths) + (self.AVG_AGRESSION * np.min(depths))
            p1 = (min(p[0] for p in cluster), min(p[2] for p in cluster))
            p2 = (max(p[1] for p in cluster), max(p[2] for p in cluster))
            center = (p1[0] + (p2[0] - p1[0]) // 2, p1[1] + (p2[1] - p1[1]) // 2)
            objects.append((center, median_depth))
        return objects

    def __getBBox(self, cluster) -> tuple:
        x1 = min(p[0] for p in cluster)
        x2 = max(p[1] for p in cluster)
        y1 = min(p[2] for p in cluster)
        y2 = max(p[2] for p in cluster)
        return x1, y1, x2, y2

    def __computeIntersectionArea(self, bbox_a, bbox_b) -> float:
        xa1, ya1, xa2, ya2 = bbox_a
        xb1, yb1, xb2, yb2 = bbox_b
        xi1 = max(xa1, xb1)
        yi1 = max(ya1, yb1)
        xi2 = min(xa2, xb2)
        yi2 = min(ya2, yb2)
        if xi2 <= xi1 or yi2 <= yi1:
            return 0
        return (xi2 - xi1) * (yi2 - yi1)