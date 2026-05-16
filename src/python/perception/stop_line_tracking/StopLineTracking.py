import cv2
import numpy as np
from scipy.signal import find_peaks

from perception.stop_line_tracking.StopLineCluster import Cluster


class StopLineDetector:
    SLICE_PER = 5
    PEAK_WIDTH = [3, 12]
    PEAK_PROMINENCE = 60
    PEAK_PERIOD = 10

    CLUSTER_APPEND_SCORE = 2
    DIRECTION_REL_INFLUENCE = 0.75
    CLUSTER_MAX_SKIPS = 2
    CLUSTER_MIN_SAMPLES = 8
    CLUSTER_MAX_SAMPLES = 135 // SLICE_PER

    MAXIMUM_SLOPE = 12
    MIN_WIDTH_MULT = 0.60

    LANE_CLEARANCE = 10
    CUT_CLEARANCE = 15

    def __init__(self, roi_shape, roi, logger):
        self.__left_bound = 0
        self.__right_bound = roi_shape[0]
        self.__width = roi_shape[0]
        self.__height = roi_shape[1]
        self.__logger = logger
        self.__roi = roi

        self.__clusters = []
        self.__stop_cluster = None
        self.__stop_slope = None
        self.__lost_flag = True
        self.__detect_flag = False

        self.__scale = (roi[2] - roi[0]) / self.__width

    def computeStopLineStatus(self, grayscale_frame, lane_bounds=None, condition='unlimited') -> bool:
        if not self.__validateBoundsCondition(lane_bounds, condition):
            return self.__missingReset()
        normalized_bounds = self.__normalizeBounds(lane_bounds, condition)
        lane_frame = self.__cutBounds(grayscale_frame, normalized_bounds)
        peaks = self.__getPeaks(lane_frame, self.__getColums())
        self.__clusters = self.__getClusters(peaks)
        self.__stop_cluster = self.__defineStopCluster(lane_bounds)

        if self.__stop_cluster is None:
            if not self.__lost_flag:
                self.__logger.debug('Stop line lost')
                self.__lost_flag = self.__detect_flag = True
            return self.__missingReset()
        if self.__detect_flag:
            self.__logger.info('Stop line detected')
            self.__detect_flag = self.__lost_flag = False
        return True

    def getStopLineSlope(self) -> int:
        self.__logger.debug(f'Stop line slope: {self.__stop_slope}')
        return self.__stop_slope

    def getStopLineLevel(self) -> int:
        if self.__stop_cluster is None:
            return None
        level = self.__height - self.__stop_cluster.calculate_level()
        # self.__logger.debug(f'Stop line relative coordinate: {level}')
        return level

    def resetStopLine(self):
        self.__stop_cluster = None

    def drawStopLine(self, frame):
        if self.__stop_cluster:
            self.__drawCrossLine(frame, self.__stop_cluster, (0, 235, 235), 25)

    def drawCrossLines(self, frame):
        if self.__clusters:
            for cluster in self.__clusters:
                self.__drawCrossLine(frame, cluster, (235, 125, 35), 20)

    def __drawCrossLine(self, frame, cluster, color, thickness):
        points = np.array([self.__toFrameScale(y, x) for x, y in cluster.points], np.float32)
        slope = np.tan(np.radians(cluster.calculate_inclination()))
        projected_points = np.array([
            [x, slope * (x - points[0, 0]) + points[0, 1]] for x in points[:, 0]
        ], dtype=np.int32)
        cv2.polylines(frame, [projected_points], isClosed=False, color=color, thickness=thickness)

    def __missingReset(self) -> bool:
        self.__clusters = []
        self.__stop_cluster = None
        self.__stop_slope = None
        return False

    def __normalizeBounds(self, bounds, condition):
        if bounds is None:
            if condition != 'unlimited':
                self.__logger.warn('No lane bounds provided')
            return (0, self.__width)
        left, right = bounds
        return (
            left if left is not None else 0,
            right if right is not None else self.__width,
        )

    def __validateBoundsCondition(self, bounds, bounds_condition) -> bool:
        if bounds is None or bounds_condition == 'unlimited':
            return True

        left, right = bounds
        if bounds_condition == 'both':
            return left is not None and right is not None
        elif bounds_condition == 'left':
            return left is not None
        elif bounds_condition == 'right':
            return right is not None
        return True

    def __cutBounds(self, frame_grayscale, normalized_bounds) -> np.array:
        left, right = normalized_bounds
        self.__left_bound = max(left - self.CUT_CLEARANCE, 0)
        self.__right_bound = min(right + self.CUT_CLEARANCE, self.__width)
        return frame_grayscale[:, self.__left_bound : self.__right_bound]

    def __getColums(self) -> list:
        width = self.__right_bound - self.__left_bound
        return [i for i in range(0, width, self.SLICE_PER)]

    def __getPeaks(self, lane_frame, columns) -> list:
        peaks = []
        for column in columns:
            slice = lane_frame[:, column]
            peaks_indexes = self.__getSlicePeaks(slice)
            slice_peaks = [[index, column] for index in peaks_indexes]
            peaks.append(slice_peaks)
        return peaks

    def __getClusters(self, peaks) -> list:
        clusters = [Cluster(peak) for peak in peaks[0]]

        for slice_peaks in peaks[1:]:
            matched_peaks = [False] * len(slice_peaks)

            for cluster in clusters:
                if not cluster.active:
                    continue

                cluster.skip_count += 1
                best_fit = None
                smallest_score = None

                base_direction = cluster.calculate_ybase_direction()
                for i, peak in enumerate(slice_peaks):
                    if matched_peaks[i]:
                        continue
                    dist = cluster.points[-1][0] - peak[0]
                    append_score = abs(dist) - self.DIRECTION_REL_INFLUENCE * base_direction * dist
                    if append_score <= self.CLUSTER_APPEND_SCORE and (
                        smallest_score is None or append_score < smallest_score):
                        smallest_score = append_score
                        best_fit = (i, peak)

                if best_fit is not None:
                    i, peak = best_fit
                    cluster.add_point(peak)
                    matched_peaks[i] = True
                elif cluster.skip_count > self.CLUSTER_MAX_SKIPS:
                    cluster.active = False
                    if len(cluster) < self.CLUSTER_MIN_SAMPLES:
                        clusters.remove(cluster)

            for i, peak in enumerate(slice_peaks):
                if not matched_peaks[i]:
                    clusters.append(Cluster(peak))

        clusters = [cluster for cluster in clusters
                    if len(cluster) >= self.CLUSTER_MIN_SAMPLES
                    and len(cluster) < self.CLUSTER_MAX_SAMPLES]
        for cluster in clusters:
            cluster.points = cluster.points[1:-1]
        return clusters

    def __defineStopCluster(self, bounds) -> object:
        if not self.__clusters:
            return None

        best_fit = None
        smallest_slope = self.MAXIMUM_SLOPE
    
        min_cluster_width = 0
        if bounds is not None and bounds[0] is not None and bounds[1] is not None:
            min_cluster_width = (bounds[1] - bounds[0]) * self.MIN_WIDTH_MULT

        for cluster in self.__clusters:

            cluster_width = len(cluster) * self.SLICE_PER
            if min_cluster_width > 0 and cluster_width < min_cluster_width:
                continue

            if bounds is not None:
                centroid = cluster.calculate_centroid() + self.__left_bound
                if bounds[0] is not None and centroid < bounds[0] + self.LANE_CLEARANCE:
                    continue
                if bounds[1] is not None and centroid > bounds[1] - self.LANE_CLEARANCE:
                    continue

            slope = cluster.calculate_inclination()
            if abs(slope) <= self.MAXIMUM_SLOPE and abs(slope) < abs(smallest_slope):
                smallest_slope = slope
                best_fit = cluster

        self.__stop_slope = smallest_slope
        return best_fit

    def __getSlicePeaks(self, slice) -> list:
        _, props = find_peaks(slice,
            width=self.PEAK_WIDTH,
            prominence=self.PEAK_PROMINENCE,
            distance=self.PEAK_PERIOD
        )
        peaks_indexes = props['left_ips'] + (props['right_ips'] - props['left_ips']) / 2
        return [round(peak) for peak in peaks_indexes]

    def __toFrameScale(self, x, y) -> tuple:
        frame_x = round((x + self.__left_bound) * self.__scale) + self.__roi[0]
        frame_y = round(y * self.__scale) + self.__roi[1]
        return frame_x, frame_y