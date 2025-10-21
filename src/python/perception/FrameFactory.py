import cv2
import numpy
import threading
from time import time


class FrameFactory:
    LANE_ROI = (0, 365, 1280, 635)
    LANE_ROI_NEW_WIDTH = 250
    LANE_ROI_NEW_HEIGHT = round((LANE_ROI[3] - LANE_ROI[1]) * LANE_ROI_NEW_WIDTH /
                                (LANE_ROI[2] - LANE_ROI[0]))

    INJECT_TIMEOUT = 0.1

    def __init__(self, logger, client):
        self.__logger = logger
        self.__client = client
        self.__cameraInvoke()
        self.__latest_frame = self.__cam.read()[1]
        self.__send_frame = None
        self.__last_inject = time()

        self.__frame_lock = threading.Lock()
        self.__capture_thread = threading.Thread(target=self.__captureFrames, daemon=True)
        self.__capture_running = True
        self.__capture_thread.start()

        self.__send_thread = threading.Thread(target=self.__sendFrames, daemon=True)
        self.__send_running = True

    def release(self):
        self.__capture_running = False
        self.__send_running = False
        self.__capture_thread.join()
        self.__send_thread.join()
        self.__cam.release()

    def startSending(self):
        self.__logger.debug('Frames sending thread started')
        self.__send_thread.start()

    def generateFullFrame(self) -> numpy.ndarray:
        with self.__frame_lock:
            return self.__latest_frame.copy()

    def generateLaneFrame(self) -> numpy.ndarray:
        with self.__frame_lock:
            if self.__latest_frame is not None:
                frame_roi = self.__latest_frame[self.LANE_ROI[1]:self.LANE_ROI[3], 
                                                self.LANE_ROI[0]:self.LANE_ROI[2]]
                blur = cv2.resize(frame_roi, (self.LANE_ROI_NEW_WIDTH,
                                              self.LANE_ROI_NEW_HEIGHT),
                                              interpolation=cv2.INTER_AREA)
                return cv2.cvtColor(blur, cv2.COLOR_BGR2GRAY)
            return None

    def injectSendFrame(self, frame):
        with self.__frame_lock:
            self.__send_frame = frame.copy()
        self.__last_inject = time()

    def getLaneROI(self) -> tuple:
        return self.LANE_ROI

    def getLaneROIShape(self) -> tuple:
        return (self.LANE_ROI_NEW_WIDTH, self.LANE_ROI_NEW_HEIGHT)

    def __cameraInvoke(self):
        cam_set = (
            "nvarguscamerasrc "
            "wbmode=0 "
            "tnr-mode=2 "
            "tnr-strength=1 "
            "ee-mode=0 "
            "! video/x-raw(memory:NVMM), "
            "width=3280, height=1848, format=NV12, framerate=28/1 "
            "! nvvidconv "
            "flip-method=2 "
            "! video/x-raw, width=1280, height=720, format=BGRx "
            "! videoconvert "
            "! video/x-raw, format=BGR "
            "! videobalance contrast=1.25 brightness=-0.1 saturation=1.2 "
            "! appsink"
        )
        self.__cam = cv2.VideoCapture(cam_set)
        self.__logger.debug('Camera invoked')

    def __captureFrames(self):
        while self.__capture_running:
            frame = self.__cam.read()[1]
            with self.__frame_lock:
                self.__latest_frame = frame

    def __sendFrames(self):
        while self.__send_running:
            with self.__frame_lock:
                if (self.__send_frame is not None
                    ) and time() - self.__last_inject < self.INJECT_TIMEOUT:
                    send_frame = self.__send_frame
                else:
                    send_frame = self.__latest_frame
            self.__client.send_image(send_frame, '/app/images/create')