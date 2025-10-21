from ultralytics import YOLO
from collections import deque
from statistics import mode
from time import time, sleep
import threading
import cv2

from perception.object_detection.LightColorDetection import LightColor


class ObjectsDetector:
    ECO_MODE_PER = 0.1
    FAST_MODE_PER = 0.05
    UPD_PER = 0.015

    SIGN_BUFFER_SIZE = 15
    DETECT_CONFIDENCE = 0.35
    DEFAULT_CONFIDENCE = 0.65

    MAX_AREA_SIZE = 150
    NO_CARE_REL_POS = 0.39
    EXCLUSION_REL_POS_X = 0.15
    EXCLUSION_REL_POS_Y = 0.28
    FRAME_WIDTH = 1280
    FRAME_HIGHT = 720

    NO_CARE_DIST = FRAME_WIDTH * NO_CARE_REL_POS
    EXCLUSION_DIST_X = FRAME_WIDTH * EXCLUSION_REL_POS_X
    EXCLUSION_DIST_Y = FRAME_HIGHT * EXCLUSION_REL_POS_Y
    CUSTOM_CONF = {
        'Car' : 0.69,
        'Lucy' : 0.75,
        'Parking' : 0.85,
        'Round-about' : 0.52,
        'Crosswalk' : 0.54,
        'Highway_entrance' : 0.63,
        'Highway_exit' : 0.54,
        'No-entry' : 0.85,
        'Stop' : 0.35
    }
    DETECTIONS = [
        'Car', 'Crosswalk', 'Highway_entrance', 'Highway_exit', 'Light',
        'Lucy', 'No-entry', 'Parking', 'Priority', 'Round-about', 'Stop'
    ]

    def __init__(self, camera, logger):
        self.__model = YOLO('src/python/perception/object_detection/best.engine')
        self.__clr_detector = LightColor()
        self.__camera = camera
        self.__logger = logger

        self.__running = True
        self.__data_lock = threading.Lock()
        self.__detect_thread = threading.Thread(target=self.__detectionThread)

        self.__fps = 0
        self.__last_detect = time()
        self.__fast_detect = False
        self.__last_results = None
        self.__detections = {
            'lucy': False,
            'car': False,
            'sign': 'None'
        }

    def startDetection(self):
        self.__detect_thread.start()

    def switchDetectionMode(self):
        if self.__fast_detect:
            self.__switchToEco()
            return
        self.__switchToAccelerated()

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

    def getFPS(self) -> int:
        with self.__data_lock:
            return self.__fps

    def drawDetections(self, frame):
        with self.__data_lock:
            if self.__last_results is not None:
                for box in self.__last_results:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    label = self.DETECTIONS[int(box.cls[0])]
                    color = self.__getClassColor(label)

                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
                    text_width, text_height = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 2)[0]
                    cv2.rectangle(frame, (x1, y1 - text_height - 12), (x1 + text_width, y1), color, -1)
                    cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 1.15, (42, 30, 95), 2)

    def stop(self):
        self.__running = False
        self.__detect_thread.join()

    def __updateDetections(self, frame):
        detections = {'lucy': False, 'car': False, 'sign': 'None'}
        if self.__last_results is not None:
            for box in self.__last_results:
                object = self.DETECTIONS[int(box.cls[0])]
                if object != 'Car' and object != 'Lucy' and detections['sign'] == 'None':
                    detections['sign'] = object
                    if object == 'Light':
                        self.__updateColor(frame, box)
                if object == 'Car' and not self.__isParkingCar(box):
                    detections['car'] = True
                if object == 'Lucy': detections['lucy'] = True

        with self.__data_lock:
            if self.__fast_detect:
                self.__detections['lucy'].append(detections['lucy'])
                self.__detections['car'].append(detections['car'])
                self.__detections['sign'].append(detections['sign'])
            else:
                self.__detections.update(detections)

    def __updateColor(self, frame, box):
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        light_roi = frame[y1:y2, x1:x2]
        with self.__data_lock:
            self.__clr_detector.updateColor(light_roi)

    def __detectionThread(self):
        prev_det = time()
        while self.__running:
            sleep(self.UPD_PER)
            if time() - prev_det >= (self.FAST_MODE_PER if self.__fast_detect else self.ECO_MODE_PER):
                prev_det = time()
                frame = self.__camera.generateFullFrame()
                self.__detect(frame)
                self.__updateDetections(frame)

    def __switchToAccelerated(self):
        self.__logger.debug('Switched to accelerated detection mode')
        with self.__data_lock:
            self.__clr_detector.reset()
            last_lucy = self.__detections['lucy'] if isinstance(self.__detections['lucy'], bool) else False
            last_car = self.__detections['car'] if isinstance(self.__detections['car'], bool) else False
            last_sign = self.__detections['sign'] if isinstance(self.__detections['sign'], str) else 'None'
            self.__detections = {
                'lucy': deque([last_lucy], maxlen=self.SIGN_BUFFER_SIZE),
                'car': deque([last_car], maxlen=self.SIGN_BUFFER_SIZE),
                'sign': deque([last_sign], maxlen=self.SIGN_BUFFER_SIZE),
            }
            self.__fast_detect = True

    def __switchToEco(self):
        self.__logger.debug('Switched to eco detection mode')
        with self.__data_lock:
            if isinstance(self.__detections['lucy'], deque) and self.__detections['lucy']:
                last_detections = {key: self.__detections[key][-1] for key in self.__detections}
            else:
                last_detections = {'lucy': False, 'car': False, 'sign': 'None'}
            self.__detections = last_detections
            self.__fast_detect = False

    def __detect(self, frame):
        results = self.__model.predict(frame, conf=self.DETECT_CONFIDENCE)[0]
        results = self.__filterDetections(results)
        with self.__data_lock:
            self.__updateFPS()
            self.__last_results = results

    def __updateFPS(self):
        curr_time = time()
        self.__fps = round(1 / (curr_time - self.__last_detect))
        self.__last_detect = curr_time

    def __findMode(self, buffer) -> str | bool:
        if isinstance(buffer, deque) and buffer:
            buffer = [item for item in buffer if item != 'None']
            if buffer:
                return mode(buffer)
            return 'None'
        return buffer

    def __getClassColor(self, label):
        if label == 'Car' or label == 'Lucy':
            return (0, 205, 245)
        return (255, 215, 120)
    
    def __isParkingCar(self, box):
        x1, _, x2, _ = map(int, box.xyxy[0])
        center = (x1 + (x2 - x1) // 2)
        if center < self.NO_CARE_DIST or center > self.FRAME_WIDTH - self.NO_CARE_DIST:
            return True
        return False

    def __validateSize(self, box) -> bool:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        area = ((x2 - x1) * (y2 - y1)) // 1000
        if area < self.MAX_AREA_SIZE:
            return True
        return False

    def __validatePosition(self, box) -> bool:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        center_x, center_y = (x1 + (x2 - x1) // 2), (y1 + (y2 - y1) // 2)
        if center_y > self.FRAME_HIGHT - self.EXCLUSION_DIST_Y:
            if center_x > self.EXCLUSION_DIST_X and center_x < self.FRAME_WIDTH - self.EXCLUSION_DIST_X:
                return True
            return False
        return True

    def __filterDetections(self, results) -> list:
        if results is not None:
            filtered_results = []
            for box in results.boxes:
                confidence = box.conf
                object = self.DETECTIONS[int(box.cls[0])]
                confidence_thres = self.CUSTOM_CONF.get(object, self.DEFAULT_CONFIDENCE)
                valid_params = self.__validateSize(box) and self.__validatePosition(box)
                if confidence > confidence_thres and valid_params:
                    filtered_results.append(box)
            return filtered_results
        return None