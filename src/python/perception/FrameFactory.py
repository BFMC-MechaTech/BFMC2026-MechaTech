import cv2
import numpy
import threading
import pyrealsense2
from time import time


class FrameFactory:
    LANE_ROI = (0, 365, 1280, 635)
    LANE_ROI_NEW_WIDTH = 250
    LANE_ROI_NEW_HEIGHT = round((LANE_ROI[3] - LANE_ROI[1]) * LANE_ROI_NEW_WIDTH /
                                (LANE_ROI[2] - LANE_ROI[0]))
    DEPTH_FRAME_WIDTH = 250
    DEPTH_FRAME_HEIGHT = round(480 * DEPTH_FRAME_WIDTH / 640)

    INJECT_TIMEOUT = 0.1

    def __init__(self, logger, client):
        self.__logger = logger
        self.__client = client
        self.__camerasInvoke()
        self.__latest_rgb_frame = self.__rgb_cam.read()[1]
        self.__latest_depth_frame = self.__depth_cam.wait_for_frames()
        self.__send_frame = None
        self.__last_inject = time()

        displacement_poly = numpy.load('src/python/perception/depth_to_rgb_poly.npz')
        self.__coeffs_x = displacement_poly["coeffs_x"]
        self.__coeffs_y = displacement_poly["coeffs_y"]
        self.__initThreads()

    def release(self):
        self.__rgb_capture_running = False
        self.__depth_capture_running = False
        self.__send_running = False
        self.__rgb_capture_thread.join()
        self.__depth_capture_thread.join()
        self.__send_thread.join()
        self.__rgb_cam.release()
        self.__depth_cam.stop()

    def startSending(self):
        self.__logger.debug('Frames sending thread started')
        self.__send_thread.start()

    def generateFullFrame(self) -> numpy.ndarray:
        with self.__rgb_frame_lock:
            return self.__latest_rgb_frame.copy()

    def generateLaneFrame(self) -> numpy.ndarray:
        with self.__rgb_frame_lock:
            if self.__latest_rgb_frame is None:
                return None
            frame_roi = self.__latest_rgb_frame[self.LANE_ROI[1]:self.LANE_ROI[3], 
                                            self.LANE_ROI[0]:self.LANE_ROI[2]]
        blur = cv2.resize(frame_roi, (self.LANE_ROI_NEW_WIDTH,
                                        self.LANE_ROI_NEW_HEIGHT),
                                        interpolation=cv2.INTER_AREA)
        return cv2.cvtColor(blur, cv2.COLOR_BGR2GRAY)

    def bookDepthFrame(self):
        with self.__depth_cond:
            self.__depth_booked = True

    def releaseDepthFrame(self):
        with self.__depth_cond:
            self.__depth_booked = False
            self.__depth_cond.notify_all()

    def generateDepthFrame(self) -> numpy.ndarray:
        with self.__depth_frame_lock:
            if self.__latest_depth_frame is None:
                return None
            depth_frame = numpy.asanyarray(self.__latest_depth_frame.get_depth_frame().get_data())
        return cv2.resize(depth_frame, (self.DEPTH_FRAME_WIDTH,
                                        self.DEPTH_FRAME_HEIGHT),
                                        interpolation=cv2.INTER_AREA)

    def projectDepthPointToRGB(self, depth_point) -> tuple:
        u, v = depth_point
        x = numpy.array([1, u, v, u*u, u*v, v*v])
        xr = x @ self.__coeffs_x
        yr = x @ self.__coeffs_y
        return int(round(xr)), int(round(yr))

    def injectSendFrame(self, frame):
        with self.__rgb_frame_lock:
            self.__send_frame = frame.copy()
        self.__last_inject = time()

    def getLaneROI(self) -> tuple:
        return self.LANE_ROI

    def getLaneROIShape(self) -> tuple:
        return (self.LANE_ROI_NEW_WIDTH, self.LANE_ROI_NEW_HEIGHT)

    def getDepthFrameShape(self) -> tuple:
        return (self.DEPTH_FRAME_WIDTH, self.DEPTH_FRAME_HEIGHT)

    def __camerasInvoke(self):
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
        self.__rgb_cam = cv2.VideoCapture(cam_set, cv2.CAP_GSTREAMER)
        self.__logger.debug('RGB camera invoked')

        self.__depth_cam = pyrealsense2.pipeline()
        config = pyrealsense2.config()
        config.enable_stream(pyrealsense2.stream.depth, 640, 480,
                             pyrealsense2.format.z16, 30)
        self.__depth_cam.start(config)
        self.__logger.debug('Depth camera invoked')

    def __initThreads(self):
        self.__rgb_frame_lock = threading.Lock()
        self.__rgb_capture_thread = threading.Thread(target=self.__captureRGBFrames, daemon=True)
        self.__rgb_capture_running = True
        self.__rgb_capture_thread.start()

        self.__depth_frame_lock = threading.Lock()
        self.__depth_cond = threading.Condition(self.__depth_frame_lock)
        self.__depth_capture_thread = threading.Thread(target=self.__captureDepthFrames, daemon=True)
        self.__depth_capture_running = True
        self.__depth_booked = False
        self.__depth_capture_thread.start()

        self.__send_thread = threading.Thread(target=self.__sendRGBFrames, daemon=True)
        self.__send_running = True

    def __captureRGBFrames(self):
        while self.__rgb_capture_running:
            rgb_frame = self.__rgb_cam.read()[1]
            with self.__rgb_frame_lock:
                self.__latest_rgb_frame = rgb_frame

    def __captureDepthFrames(self):
        while self.__depth_capture_running:
            raw_depth_frame = self.__depth_cam.wait_for_frames()
            with self.__depth_cond:
                while self.__depth_booked:
                    self.__depth_cond.wait()
                self.__latest_depth_frame = raw_depth_frame

    def __sendRGBFrames(self):
        while self.__send_running:
            with self.__rgb_frame_lock:
                if (self.__send_frame is not None
                    ) and time() - self.__last_inject < self.INJECT_TIMEOUT:
                    send_frame = self.__send_frame
                else:
                    send_frame = self.__latest_rgb_frame
            self.__client.send_image(send_frame, '/app/images/create')