from ultralytics import YOLO
from collections import deque
from statistics import mode
from time import time, sleep
import numpy as np
import threading
import queue
import cv2

from perception.object_detection.ObstacleSpeedEstimation import ObstacleSpeedEstimator
from perception.object_detection.LightColorDetection import LightColorDetector
from perception.object_detection.DepthObjectDetection import DepthDetector


class ObjectDetectionProcessor:
    ECO_MODE_PER = 0.12
    FAST_MODE_PER = 0.075
    UPD_PER = 0.015

    SIGN_BUFFER_SIZE = 12
    OBSTACLE_BUFFER_SIZE = 3
    DETECT_CONFIDENCE = 0.32
    DEFAULT_CONFIDENCE = 0.45
    NO_DEPTH_CONF_BIAS = 0.25

    MAX_AREA = 150
    MAX_RAW_DEPTH = 850
    EXCLUSION_REL_POS_Y = 0.2
    BBOX_REL_BRIM = 0.15
    OUT_LANE_REL_POS = 0.38
    PASSIVE_LUCY_BOUND_BIAS = 0.07
    BOUND_ANGLE_DISTOR_COEF = 0.95

    DEPTH_TO_CAR_FRONT = 135
    LANE_BOUNDS_BASE_Y = 620
    FRAME_WIDTH = 1280
    FRAME_HEIGHT = 720

    OUT_LANE_DIST = FRAME_WIDTH * OUT_LANE_REL_POS
    LUCY_BOUND_BIAS_DIST = FRAME_WIDTH * PASSIVE_LUCY_BOUND_BIAS
    EXCLUSION_DIST_Y = FRAME_HEIGHT * EXCLUSION_REL_POS_Y
    CUSTOM_CONF = {
        'Lucy' : 0.42,
        'Parking' : 0.65,
        'Crosswalk' : 0.35,
        'Highway_entrance' : 0.50,
        'Highway_exit' : 0.40,
        'Roundabout' : 0.70,
        'No-entry' : 0.67,
        'One-way' : 0.68,
        'Light' : 0.42,
        'Stop' : 0.35,
        'Car' : 0.40
    }
    DETECTIONS = [
        'Car', 'Crosswalk', 'Highway_entrance', 'Highway_exit',
        'Light', 'Lucy', 'No-entry', 'Parking',
        'Priority', 'Round-about', 'Stop', 'One-way'
    ]

    def __init__(self, camera, logger, nucleo, lane_tracker):
        self.__model = YOLO('src/python/perception/object_detection/best.engine', 'detect')
        self.__depth_detector = DepthDetector(camera.getDepthFrameShape())
        self.__obs_speed_estimator = ObstacleSpeedEstimator()
        self.__clr_detector = LightColorDetector()
        self.__camera = camera
        self.__logger = logger
        self.__nucleo = nucleo
        self.__lane_tracker = lane_tracker

        self.__running = True
        self.__data_lock = threading.Lock()
        self.__processing_queue = queue.Queue(maxsize=1)
        self.__detect_thread = threading.Thread(target=self.__detectionLoop)
        self.__process_thread = threading.Thread(target=self.__processingLoop)

        self.__fps = 0
        self.__last_detect = time()
        self.__fast_detect = False
        self.__last_results = None
        self.__detections = {
            'lucy': False,
            'car': False,
            'sign': 'None',
            'depth': {
                'obstacle': None,
                'sign': None
            }
        }

    def startDetection(self):
        self.__process_thread.start()
        self.__detect_thread.start()

    def switchDetectionMode(self):
        if self.__fast_detect:
            self.__switchToEco()
            return
        self.__switchToAccelerated()

    def isFastMode(self) -> bool:
        return self.__fast_detect

    def getSign(self) -> str:
        with self.__data_lock:
            return self.__findMode(self.__detections['sign'])

    def getLightColor(self) -> str:
        with self.__data_lock:
            return self.__clr_detector.getColor()

    def getLucyStatus(self) -> bool:
        with self.__data_lock:
            return self.__findMode(self.__detections['lucy'])

    def getCarStatus(self) -> bool:
        with self.__data_lock:
            return self.__findMode(self.__detections['car'])

    def getObstacleDistance(self) -> int:
        with self.__data_lock:
            return self.__detections['depth']['obstacle']

    def getSignDistance(self) -> int:
        with self.__data_lock:
            return self.__detections['depth']['sign']

    def getObstacleSpeed(self) -> float:
        with self.__data_lock:
            return self.__obs_speed_estimator.getSpeed()

    def getRelevantObjectsData(self) -> list:
        with self.__data_lock:
            if self.__last_results is None:
                return []
            results = list(self.__last_results)
            final_sign = self.__findMode(self.__detections['sign'])
        return self.__collectObjectsData(final_sign, results)

    def getFPS(self) -> int:
        with self.__data_lock:
            return self.__fps

    def drawDetections(self, frame):
        with self.__data_lock:
            if self.__last_results is None:
                return
            results = list(self.__last_results)
        for box, depth in results:
            self.__drawDetection(frame, box, depth)

    def stop(self):
        self.__running = False
        self.__detect_thread.join()
        self.__processing_queue.put(None)
        self.__process_thread.join()

    def __collectObjectsData(self, final_sign, results) -> list:
        objects = []
        sign_center_x, sign_depth = None, None
        for box, depth in results:
            obj = self.DETECTIONS[int(box.cls[0])]
            if obj == 'Car' or obj == 'Lucy':
                center_x = self.__findBBoxXCenter(box)
                objects.append((obj, depth, center_x))
                continue
            if final_sign != 'None' and sign_center_x is None:
                sign_center_x = self.__findBBoxXCenter(box)
                sign_depth = depth
        if final_sign != 'None':
            objects.append((final_sign, sign_depth, sign_center_x))
        return objects

    def __updateDetections(self, frame):
        detections = self.__fetchResults(frame)
        speed = self.__nucleo.getReadings('measured speed')
        with self.__data_lock:
            self.__obs_speed_estimator.update(detections['depth']['obstacle'], speed)
            if self.__fast_detect:
                self.__detections['lucy'].append(detections['lucy'])
                self.__detections['car'].append(detections['car'])
                self.__detections['sign'].append(detections['sign'])
                self.__detections['depth'] = detections['depth']
            else:
                self.__detections.update(detections)

    def __fetchResults(self, frame) -> dict:
        detections = {'lucy': False, 'car': False, 'sign': 'None',
                      'depth': {'obstacle': None, 'sign': None}}
        if self.__last_results is not None:
            for box, depth in self.__last_results:
                object = self.DETECTIONS[int(box.cls[0])]
                if object not in ('Car', 'Lucy') and detections['sign'] == 'None':
                    detections['sign'] = object
                    detections['depth']['sign'] = depth
                    if object == 'Light':
                        self.__updateColor(frame, box)
                if object == 'Car' and not self.__isOutOfLaneCar(box):
                    self.__updateObstacleDepth(detections, depth)
                    detections['car'] = True
                if object == 'Lucy' and not self.__isPassiveLucy(box):
                    self.__updateObstacleDepth(detections, depth)
                    detections['lucy'] = True
        return detections

    def __updateColor(self, frame, box):
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        light_roi = frame[y1:y2, x1:x2]
        with self.__data_lock:
            self.__clr_detector.updateColor(light_roi)

    def __detectionLoop(self):
        prev_det = time()
        while self.__running:
            sleep(self.UPD_PER)
            if time() - prev_det >= (self.FAST_MODE_PER if self.__fast_detect else self.ECO_MODE_PER):
                prev_det = time()
                self.__camera.bookDepthFrame()
                rgb_frame = self.__camera.generateFullFrame()
                detections = self.__model.predict(rgb_frame, conf=self.DETECT_CONFIDENCE)[0]
                depth_frame = self.__camera.generateDepthFrame()
                self.__camera.releaseDepthFrame()

                self.__updateFPS()
                filtered_detections = self.__filterDetections(detections)
                queue = self.__processing_queue
                if not queue.full():
                    queue.put_nowait((rgb_frame, filtered_detections, depth_frame))

    def __processingLoop(self):
        while True:
            data = self.__processing_queue.get()
            if data is None:
                break
            rgb_frame, filtered_detections, depth_frame = data
            depth_augmented = self.__processDepthAndValidate(filtered_detections, depth_frame)
            with self.__data_lock:
                self.__last_results = depth_augmented
            self.__updateDetections(rgb_frame)

    def __switchToAccelerated(self):
        self.__logger.debug('Switched to accelerated detection mode')
        with self.__data_lock:
            self.__clr_detector.reset()
            self.__detections = {
                'lucy': deque([self.__detections['lucy']], maxlen=self.OBSTACLE_BUFFER_SIZE),
                'car': deque([self.__detections['car']], maxlen=self.OBSTACLE_BUFFER_SIZE),
                'sign': deque([self.__detections['sign']], maxlen=self.SIGN_BUFFER_SIZE),
                'depth': self.__detections['depth']
            }
        self.__fast_detect = True

    def __switchToEco(self):
        self.__logger.debug('Switched to eco detection mode')
        with self.__data_lock:
            deque_len = len(self.__detections['lucy'])
            self.__logger.debug(f'Buffered detections during fast mode: {deque_len}')
            self.__detections = {
                'lucy': self.__detections['lucy'][-1],
                'car': self.__detections['car'][-1],
                'sign': self.__detections['sign'][-1],
                'depth': self.__detections['depth']
            }
        self.__fast_detect = False

    def __updateFPS(self):
        curr_time = time()
        self.__fps = round(1 / (curr_time - self.__last_detect))
        self.__last_detect = curr_time

    def __drawDetection(self, frame, box, depth):
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        label = self.DETECTIONS[int(box.cls[0])]
        color = self.__getClassColor(label)

        if depth is not None:
            label += f" {depth/1000:.2f}m"
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        text_width, text_height = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 2)[0]
        cv2.rectangle(frame, (x1, y1 - text_height - 12), (x1 + text_width, y1), color, -1)
        cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 1.15, (42, 30, 95), 2)

    def __isOutOfLaneCar(self, box) -> bool:
        cx, cy = self.__findBBoxCenter(box)
        left, right = self.__lane_tracker.getScaledLaneBounds()
        left_edge = self.__projectLaneEdge(*left, target_y=cy) if left else None
        right_edge = self.__projectLaneEdge(*right, target_y=cy) if right else None
        if left_edge is not None or right_edge is not None:
            return (left_edge is not None and cx < left_edge) or (right_edge is not None and cx > right_edge)
        return cx < self.OUT_LANE_DIST or cx > self.FRAME_WIDTH - self.OUT_LANE_DIST

    def __isPassiveLucy(self, box) -> bool:
        center = self.__findBBoxXCenter(box)
        left_bound, right_bound = self.__lane_tracker.getScaledLaneBounds()
        if left_bound is not None and right_bound is not None:
            left_limit = left_bound[0] - self.LUCY_BOUND_BIAS_DIST
            right_limit = right_bound[0] + self.LUCY_BOUND_BIAS_DIST
            if center < left_limit or center > right_limit:
                return True
        return False

    def __validateSize(self, box) -> bool:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        area = ((x2 - x1) * (y2 - y1)) // 1000
        if area < self.MAX_AREA:
            return True
        return False

    def __validatePosition(self, box) -> bool:
        _, y1, _, y2 = map(int, box.xyxy[0])
        center_y = y1 + (y2 - y1) // 2
        if center_y > self.FRAME_HEIGHT - self.EXCLUSION_DIST_Y:
            return False
        return True

    def __filterDetections(self, detections) -> list:
        if detections is not None:
            filtered_detections = []
            for box in detections.boxes:
                object = self.DETECTIONS[int(box.cls[0])]
                confidence_thres = self.CUSTOM_CONF.get(object, self.DEFAULT_CONFIDENCE)
                valid_params = self.__validateSize(box) and self.__validatePosition(box)
                if box.conf > confidence_thres and valid_params:
                    filtered_detections.append(box)
            return filtered_detections
        return None

    def __processDepthAndValidate(self, filtered_detections, depth_frame) -> list:
        if filtered_detections is None:
            return None
        depth_detections = self.__depth_detector.detectDepthObjects(depth_frame)
        mapped_depth_detections = self.__mapDetections(depth_detections)
        validated_results = []
        for box in filtered_detections:
            depth = self.__matchDepthToBox(box, mapped_depth_detections)
            if depth is not None:
                validated_results.append((box, depth))
            else:
                if self.__acceptWithoutDepth(box):
                    validated_results.append((box, None))
        return validated_results

    def __matchDepthToBox(self, box, depth_detections) -> float:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        width, height = x2 - x1, y2 - y1

        x1_ext = int(x1 - width * self.BBOX_REL_BRIM)
        y1_ext = int(y1 - height * self.BBOX_REL_BRIM)
        x2_ext = int(x2 + width * self.BBOX_REL_BRIM)
        y2_ext = int(y2 + height * self.BBOX_REL_BRIM)

        for center, depth in depth_detections:
            if depth > self.MAX_RAW_DEPTH:
                continue
            cx, cy = center
            if x1_ext <= cx <= x2_ext and y1_ext <= cy <= y2_ext:
                return max(round(depth - self.DEPTH_TO_CAR_FRONT), 0)
        return None

    def __acceptWithoutDepth(self, box) -> bool:
        obj = self.DETECTIONS[int(box.cls[0])]
        default_conf = self.CUSTOM_CONF.get(obj, self.DEFAULT_CONFIDENCE)
        return box.conf > default_conf + self.NO_DEPTH_CONF_BIAS

    def __mapDetections(self, depth_detections) -> list:
        return [
            (self.__camera.projectDepthPointToRGB(center), depth)
            for center, depth in depth_detections
        ]

    def __projectLaneEdge(self, base_x, slope, target_y) -> int:
        dy = target_y - self.LANE_BOUNDS_BASE_Y
        dx = dy * np.tan(np.radians(self.BOUND_ANGLE_DISTOR_COEF * slope))
        return round(base_x + dx)

    @staticmethod
    def __findMode(buffer) -> str | bool:
        if isinstance(buffer, deque) and buffer:
            buffer = [item for item in buffer if item != 'None']
            if buffer:
                return mode(buffer)
            return 'None'
        return buffer

    @staticmethod
    def __updateObstacleDepth(detections, depth):
        if depth is None:
            return
        current = detections['depth']['obstacle']
        if current is None or depth < current:
            detections['depth']['obstacle'] = depth

    @staticmethod
    def __findBBoxXCenter(box) -> int:
        x1, _, x2, _ = map(int, box.xyxy[0])
        return x1 + (x2 - x1) // 2

    @staticmethod
    def __findBBoxCenter(box) -> tuple:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        return x1 + (x2 - x1) // 2, y1 + (y2 - y1) // 2

    @staticmethod
    def __getClassColor(label) -> tuple:
        if label == 'Car' or label == 'Lucy':
            return (0, 205, 245)
        return (255, 215, 120)