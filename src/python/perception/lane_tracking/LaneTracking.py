import cv2
import numpy as np
from time import time
from scipy.signal import find_peaks

from perception.lane_tracking.LaneLineCluster import Cluster
from perception.lane_tracking.LineCentroidFilter import Filter


class LaneTracker:
    SLICE_PER = 3
    PEAK_WIDTH = [4, 14]
    PEAK_WIDTH_THICK = [6, 65]
    PEAK_PROMINENCE_DEF = 80
    PEAK_PERIOD = 3
    PEAK_PERIOD_THICK = 72

    OPT_PROM_MIN = 20
    OPT_PROM_MAX = 120
    OPT_STEP = 10
    OPT_FILTER_COEF = 0.65
    LENGTH_REWARD = 2.5
    NOISE_PENALTY_BOOST = 1.5

    CLUSTER_APPEND_SCORE = 7
    DIRECTION_REL_INFLUENCE = 0.65
    CLUSTER_MAX_SKIPS = 4
    CLUSTER_MAX_SKIPS_THICK = 9
    CLUSTER_MIN_SAMPLES = 5

    DASHED_LINE_REL_THRES = 0.45

    APPEND_DIST = 15
    MUTUAL_DIST = 62
    CENTER_DRIFT_FROM_SLOPE_CONV_COEF = 0.72
    ADHERENCE_REL_DIST = 0.24

    WIDE_LANE_REL_DIST = 0.6
    RIGHT_TRAFFIC_REL_BIAS = 0.15
    HIGHWAY_EXT_SLOPE_THRES = 50
    CROSSWALK_THRES_LINE_AMT = 3
    CROSSWALK_THRES_LINE_REL_PER = 0.2

    AMPLIFIER = 2

    def __init__(self, roi_shape, roi, logger):
        self.__logger = logger
        self.__line_left = Filter()
        self.__line_right = Filter()
        self.__lines = []
        self.__properties = []
        self.__lane_lines = []
        self.__width = roi_shape[0]
        self.__roi = roi

        self.__center = self.__width >> 1
        self.__wide_lane_dist = round(self.__width * self.WIDE_LANE_REL_DIST)
        self.__right_traffic_bias = round(self.__width * self.RIGHT_TRAFFIC_REL_BIAS)
        self.__crosswalk_line_per = round(self.__width * self.CROSSWALK_THRES_LINE_REL_PER)
        self.__adherence_left = round(self.__width * (0.5 - self.ADHERENCE_REL_DIST))
        self.__adherence_right = round(self.__width * (0.5 + self.ADHERENCE_REL_DIST))

        self.__peak_prominence = self.PEAK_PROMINENCE_DEF
        self.__scale = (roi[2] - roi[0]) / self.__width
        self.__levels = [i for i in range(0, roi_shape[1], self.SLICE_PER)]
        self.__last_compute = time()
        self.__fps = 0

        self.__context_wide_lane = False
        self.__prev_context_wide_lane = False
        self.__missing_lines_resolved = False

    def computeRawSteering(self, grayscale_frame, adherence='best', default=0,
                           thick_lines=False, missing_lines_spot=False) -> list:
        self.__updateForWideLane()
        peaks = self.__getPeaks(grayscale_frame, self.__peak_prominence, thick_lines)
        self.__lines, self.__properties = self.__getClusters(peaks, thick_lines=thick_lines)
        left_result, right_result = self.__matchCentroids(self.__properties)
        if missing_lines_spot and not self.__missing_lines_resolved:
             left_result, right_result = self.__resolveMissingMarkings2(left_result, right_result)

        self.__line_left.updateFiltValue(left_result[1] if left_result else None)
        self.__line_right.updateFiltValue(right_result[1] if right_result else None)

        self.__updateFPS()
        new_lane_lines = [
            [left_result[0], round(self.__line_left.filt_val, 1), left_result[2]
             ] if left_result else ['None', None, None],
            [right_result[0], round(self.__line_right.filt_val, 1), right_result[2]
             ] if right_result else ['None', None, None]
        ]
        self.__lane_lines = new_lane_lines
        return self.__getRawSteering(adherence, default)

    def optimizeProminence(self, frame_grayscale, thick_lines):
        best_score = -float('inf')
        best_prominences = []

        for prominence in np.arange(self.OPT_PROM_MIN, self.OPT_PROM_MAX, self.OPT_STEP):
            peaks = self.__getPeaks(frame_grayscale, prominence, thick_lines)
            clusters = self.__getClusters(peaks, True, thick_lines)

            penalty_boost = 1
            if len(clusters) > 2:
                penalty_boost = self.NOISE_PENALTY_BOOST

            score = 0
            for cluster in clusters:
                cluster_score = self.__evaluateCluster(cluster, penalty_boost)
                score += cluster_score

            if score > best_score:
                best_score = score
                best_prominences = [prominence]
            elif score == best_score:
                best_prominences.append(prominence)

        new_prominence = np.mean(best_prominences)
        self.__peak_prominence += (new_prominence - self.__peak_prominence) * self.OPT_FILTER_COEF
        self.__logger.debug(f'Peak prominence optimized: {round(self.__peak_prominence)}')

    def getLaneProperties(self) -> list:
        return [self.__lane_lines[0][0], self.__lane_lines[1][0]]

    def getHighwayExitStatus(self) -> bool:
        if self.__lane_lines[1][2] is not None:
            if self.__lane_lines[0][2] is not None:
                if self.__context_wide_lane and self.__lane_lines[1][2] > self.HIGHWAY_EXT_SLOPE_THRES:
                    return True
            if self.__lane_lines[1][2] > self.HIGHWAY_EXT_SLOPE_THRES:
                return True
        return False

    def getCrosswalkStatus(self) -> bool:
        if len(self.__lines) > self.CROSSWALK_THRES_LINE_AMT:
            centroids = [line[1] for line in self.__properties]
            distances = [centroids[i + 1] - centroids[i] for i in range(len(centroids) - 1)]
            if sum(distances) / len(distances) < self.__crosswalk_line_per:
                self.__logger.info('Crosswalk stripes detected')
                return True
        return False

    def getLaneCentroids(self) -> list:
        return [round(line[1]) if line[1] is not None else None for line in self.__lane_lines]

    def getScaledLaneBounds(self) -> list:
        current_lines = self.__lane_lines
        if not current_lines:
            return [None, None]
        bounds = []
        for line in current_lines:
            if line[1] is not None:
                bounds.append([round(line[1] * self.__scale) + self.__roi[0], line[2]])
            else:
                bounds.append(None)
        return bounds

    def resetSticking(self, silent=False):
        if not silent:
            self.__logger.debug('Lane sticking reset')
        self.__line_left.reset()
        self.__line_right.reset()

    def resetLines(self):
        self.__lines = []
        self.__lane_lines = [['None', None, None], ['None', None, None]]

    def drawLines(self, frame):
        for line in self.__lines:
            points = np.array([self.__toFrameScale(point[0], point[1]) for point in line], np.int32)
            cv2.polylines(frame, [points], isClosed=False,
                color=(47, 46, 237),
                thickness=10
            )

    def drawCentroids(self, frame):
        height = frame.shape[0]
        for line in self.__lane_lines:
            if line is not None and line[1] is not None:
                vertex, _ = self.__toFrameScale(line[1], 0)
                points = np.array([[[vertex, height - 45]],
                                  [[vertex - 27, height]],
                                  [[vertex + 27, height]]], np.int32)
                cv2.fillPoly(frame, [points], color=(35, 225, 0))

    def getFPS(self) -> int:
        return self.__fps

    def __getPeaks(self, frame_grayscale, prominence, thick_lines) -> list:
        peaks = []
        for level in self.__levels:
            slice = frame_grayscale[level]
            peaks_indexes = self.__getSlicePeaks(slice, prominence, thick_lines)
            slice_peaks = [[index, level] for index in peaks_indexes]
            peaks.append(slice_peaks)
        return peaks

    def __getClusters(self, peaks, light=False, thick_lines=False) -> tuple | list:
        clusters = [Cluster(peak) for peak in peaks[0]]

        for slice_peaks in peaks[1:]:
            matched_peaks = [False] * len(slice_peaks)

            for cluster in clusters:
                if not cluster.active:
                    continue

                cluster.skip_count += 1
                cluster.skips += 1
                best_fit = None
                smallest_score = None

                base_direction = cluster.calculate_xbase_direction()
                for index, peak in enumerate(slice_peaks):
                    if matched_peaks[index]:
                        continue
                    dist = cluster.points[-1][0] - peak[0]
                    append_score = abs(dist) - self.DIRECTION_REL_INFLUENCE * base_direction * dist
                    if append_score <= self.CLUSTER_APPEND_SCORE and (
                        smallest_score is None or append_score < smallest_score):
                        smallest_score = append_score
                        best_fit = (index, peak)

                if best_fit is not None:
                    index, peak = best_fit
                    cluster.add_point(peak)
                    matched_peaks[index] = True
                elif cluster.skip_count > (
                    self.CLUSTER_MAX_SKIPS if not thick_lines else self.CLUSTER_MAX_SKIPS_THICK):
                    cluster.active = False
                    if len(cluster) < self.CLUSTER_MIN_SAMPLES:
                        clusters.remove(cluster)

            for index, peak in enumerate(slice_peaks):
                if not matched_peaks[index]:
                    clusters.append(Cluster(peak))

        clusters = [cluster for cluster in clusters if len(cluster) >= self.CLUSTER_MIN_SAMPLES]
        clusters.sort(key=lambda cluster: cluster.calculate_centroid())

        if light:
            return [cluster.points for cluster in clusters]

        properties = self.__defineClusterProperties(clusters)
        return [cluster.points for cluster in clusters], properties

    def __evaluateCluster(self, cluster, penalty_boost) -> int:
        x_positions = [point[0] for point in cluster]
        diffs = np.diff(x_positions)

        penalty = 0
        prev_diff = diffs[0]
        for curr_diff in diffs[1:]:
            if np.sign(curr_diff) != np.sign(prev_diff):
                penalty += penalty_boost * abs(curr_diff - prev_diff)
            prev_diff = curr_diff

        return len(cluster) * self.LENGTH_REWARD - penalty

    def __matchCentroids(self, properties) -> tuple:
        left_candidate = right_candidate = None
        min_left_diff = min_right_diff = self.__width

        if self.__line_left.filt_val is None and self.__line_right.filt_val is None:
            return self.__assignByCenter(properties)

        for status, value, slope in properties:
            if self.__line_left.filt_val is None:
                if (self.__line_right.filt_val is not None and
                    value + self.MUTUAL_DIST < self.__line_right.filt_val):
                    diff = abs(self.__line_right.filt_val - value)
                    if diff < min_left_diff:
                        left_candidate = (status, value, slope)
                        min_left_diff = diff
            else:
                diff = abs(value - self.__line_left.filt_val)
                if diff <= self.APPEND_DIST and diff < min_left_diff:
                    left_candidate = (status, value, slope)
                    min_left_diff = diff

            if self.__line_right.filt_val is None:
                if (self.__line_left.filt_val is not None and
                    value - self.MUTUAL_DIST > self.__line_left.filt_val):
                    diff = abs(self.__line_left.filt_val - value)
                    if diff < min_right_diff:
                        right_candidate = (status, value, slope)
                        min_right_diff = diff
            else:
                diff = abs(value - self.__line_right.filt_val)
                if diff <= self.APPEND_DIST and diff < min_right_diff:
                    right_candidate = (status, value, slope)
                    min_right_diff = diff

        return left_candidate, right_candidate

    def __getSlicePeaks(self, slice, prominence, thick_lines) -> list:
        _, props = find_peaks(slice,
            width=self.PEAK_WIDTH if not thick_lines else self.PEAK_WIDTH_THICK,
            prominence=prominence,
            distance=self.PEAK_PERIOD if not thick_lines else self.PEAK_PERIOD_THICK
        )
        peaks_indexes = (props['right_ips'] + props['left_ips']) / 2
        return [round(peak) for peak in peaks_indexes]

    def __defineClusterProperties(self, clusters) -> list:
        properties = []
        for cluster in clusters:
            cluster_properties = []

            if cluster.skips > self.DASHED_LINE_REL_THRES * len(cluster):
                cluster_properties.append('Dashed')
            else:
                cluster_properties.append('Continuous')

            cluster_properties.extend([cluster.calculate_centroid(),
                                       cluster.calculate_endpoints_slope()])
            properties.append(cluster_properties)
        return properties

    def __assignByCenter(self, properties) -> tuple:
        left_candidate = right_candidate = None
        if len(properties) == 1:
            drift = properties[0][2] * self.CENTER_DRIFT_FROM_SLOPE_CONV_COEF
            if properties[0][1] < self.__center - drift:
                left_candidate = properties[0]
            elif properties[0][1] > self.__center - drift:
                right_candidate = properties[0]
            return left_candidate, right_candidate

        closest_left_diff = closest_right_diff = self.__center
        for status, value, slope in properties:
            if value < self.__center:
                diff = self.__center - value
                if diff < closest_left_diff:
                    left_candidate = (status, value, slope)
                    closest_left_diff = diff
            elif value > self.__center:
                diff = value - self.__center
                if diff < closest_right_diff:
                    right_candidate = (status, value, slope)
                    closest_right_diff = diff
        return left_candidate, right_candidate

    def __getRawSteering(self, adherence, default) -> int:
        left_centr = self.__lane_lines[0][1]
        right_centr = self.__lane_lines[1][1]
        if adherence == 'best' and left_centr is not None and right_centr is not None:
            if self.__context_wide_lane:
                left_err_from_mid = abs(left_centr - self.__center)
                right_err_from_mid = abs(right_centr - self.__center)
                if left_err_from_mid < right_err_from_mid - self.__right_traffic_bias:
                    return round((left_centr - self.__adherence_left) * self.AMPLIFIER)
                else:
                    return round((right_centr - self.__adherence_right) * self.AMPLIFIER)
            return round(((right_centr + left_centr) / 2 - self.__center) * self.AMPLIFIER)
        elif left_centr is not None and (
            adherence == 'left' or (adherence == 'best' and right_centr is None)):
            return round((left_centr - self.__adherence_left) * self.AMPLIFIER)
        elif right_centr is not None and (
            adherence == 'right' or (adherence == 'best' and left_centr is None)):
            return round((right_centr - self.__adherence_right) * self.AMPLIFIER)
        return default

    def __resolveMissingMarkings(self, left_cand, right_cand):
        trigger = all([left_cand, right_cand, self.__context_wide_lane, self.__line_right.filt_val is None])
        if (trigger and
            left_cand[0] == 'Continuous' and right_cand[0] == 'Dashed' and 
            left_cand[2] <= self.HIGHWAY_EXT_SLOPE_THRES):
            self.__logger.warn("Missing markings pattern detected")

            self.__line_left.filt_val, self.__line_left.missing_counter = right_cand[1], 0
            self.__line_right.reset()
            left_cand, right_cand = right_cand, None
            self.__context_wide_lane = False

        return left_cand, right_cand

    def __resolveMissingMarkings2(self, left_cand, right_cand):
        if all([left_cand, right_cand, self.__prev_context_wide_lane and not self.__context_wide_lane]):
            self.__logger.warn("Missing markings pattern detected")
            self.__line_left.filt_val = right_cand[1]
            left_cand, right_cand = right_cand, None
            self.__missing_lines_resolved = True
        self.resetSticking(True)
        return left_cand, right_cand

    def __updateForWideLane(self):
        self.__prev_context_wide_lane = self.__context_wide_lane
        left_centroid, right_centroid = self.__line_left.filt_val, self.__line_right.filt_val
        if left_centroid is not None and right_centroid is not None:
            width = abs(left_centroid - right_centroid)
            if width > self.__wide_lane_dist:
                self.__context_wide_lane = True
            else: self.__context_wide_lane = False

    def __updateFPS(self):
        curr_time = time()
        self.__fps = round(1 / (curr_time - self.__last_compute))
        self.__last_compute = curr_time

    def __toFrameScale(self, x, y) -> tuple:
        frame_x = round(x * self.__scale) + self.__roi[0]
        frame_y = round(y * self.__scale) + self.__roi[1]
        return frame_x, frame_y