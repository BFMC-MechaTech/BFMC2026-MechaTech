import cv2
import threading
import numpy as np
from time import time


class Augmentator:
    PUSH_TIMEOUT = 0.1
    MIN_FPS_PER = 0.065
    FPS_UPD_PER = 0.25
    FPS_FILT_COEF = 0.2

    TEXT_X, TEXT_Y = 15, 15
    FPS_FONT = cv2.FONT_HERSHEY_SIMPLEX
    FPS_SCALE = 1
    FPS_THICK = 2
    PADDING = 5

    FRAME_WIDTH = 1280
    CHEVRON_LEVEL = 200
    CHEVRON_SIZE = (90, 90)
    CHEVRON_COLOR = (255, 180, 60)
    BASE_TRANSPARENCY = 0.72
    TRANSPARENCY_DECR = 0.1
    CHEVRON_SPEED_FACTOR = 250
    CHEVRON_SPACING = 85
    NUM_CHEVRONS = 5

    def __init__(self, camera, detector, logger):
        self.__detector = detector
        self.__camera = camera
        self.__logger = logger

        self.__forwarded_frame = None
        self.__new_frame = False
        self.__last_fps_upd = time()
        self.__last_lane_fps = 0
        self.__last_nn_fps = 0
        self.__lane_fps = 0

        self.__running = True
        self.__condition = threading.Condition(threading.Lock())
        self.__augmentation_thread = threading.Thread(target=self.__augmentate, daemon=True)

    def start(self):
        self.__augmentation_thread.start()
        self.__logger.debug('Augmentating thread started')

    def stop(self):
        with self.__condition:
            self.__running = False
            self.__condition.notify()
        self.__augmentation_thread.join()

    def trigAugmentation(self, forwarded_frame, lane_fps):
        with self.__condition:
            self.__forwarded_frame = forwarded_frame
            self.__lane_fps = lane_fps
            self.__new_frame = True
            self.__condition.notify()

    def trigChevrons(self, passed_distance, steering):
        frame = self.__camera.generateFullFrame()
        self.__drawChevronSequence(frame, passed_distance, steering)
        self.trigAugmentation(frame, 0)

    def __augmentate(self):
        prev_push = time()
        while self.__running:
            with self.__condition:
                self.__condition.wait(timeout=self.MIN_FPS_PER)
                self.__updateFPS()
                if self.__new_frame:
                    frame = self.__forwarded_frame
                    self.__new_frame = False
                    prev_push = time()
                elif time() - prev_push > self.PUSH_TIMEOUT:
                    frame = self.__camera.generateFullFrame()
                else:
                    continue
            self.__pushFrame(frame)

    def __updateFPS(self):
        curr_time = time()
        if curr_time - self.__last_fps_upd >= self.FPS_UPD_PER:
            self.__last_fps_upd = curr_time
            curr_nn_fps = self.__detector.getFPS()
            curr_lane_fps = self.__lane_fps if self.__new_frame else 0
            self.__last_nn_fps += (curr_nn_fps - self.__last_nn_fps) * self.FPS_FILT_COEF
            self.__last_lane_fps += (curr_lane_fps - self.__last_lane_fps) * self.FPS_FILT_COEF

    def __drawFPS(self, frame):
        text1 = f'Lane FPS: {round(self.__last_lane_fps)}'
        text2 = f'NN FPS: {round(self.__last_nn_fps)}'

        size1 = cv2.getTextSize(text1, self.FPS_FONT, self.FPS_SCALE, self.FPS_THICK)[0]
        size2 = cv2.getTextSize(text2, self.FPS_FONT, self.FPS_SCALE, self.FPS_THICK)[0]
        text_width = max(size1[0], size2[0])
        text_height = size1[1] + size2[1] + self.PADDING * 2
        rect_top_left = (self.TEXT_X - self.PADDING, self.TEXT_Y - self.PADDING)
        rect_bottom_right = (self.TEXT_X + text_width + self.PADDING, self.TEXT_Y + text_height + self.PADDING)

        cv2.rectangle(frame, rect_top_left, rect_bottom_right, (175, 155, 115), -1)
        cv2.putText(frame, text1, (self.TEXT_X, self.TEXT_Y + size1[1]),
                    self.FPS_FONT, self.FPS_SCALE, (225, 225, 175), self.FPS_THICK)
        cv2.putText(frame, text2, (self.TEXT_X, self.TEXT_Y + text_height),
                    self.FPS_FONT, self.FPS_SCALE, (225, 225, 175), self.FPS_THICK)

    def __drawChevronSequence(self, frame, passed_distance, steering):
        mov_dir = 1 if steering < 0 else -1
        shift_px = round((passed_distance * self.CHEVRON_SPEED_FACTOR) % self.CHEVRON_SPACING)

        for i in range(self.NUM_CHEVRONS):
            alpha = self.BASE_TRANSPARENCY - i * self.TRANSPARENCY_DECR
            total_width = (self.NUM_CHEVRONS - 1) * self.CHEVRON_SPACING
            x = self.FRAME_WIDTH // 2 + mov_dir * ((i * self.CHEVRON_SPACING - shift_px) - total_width // 2)
            y = self.CHEVRON_LEVEL - self.CHEVRON_SIZE[1] // 2

            self.__drawChevron(frame, (x, y), alpha, steering < 0)

    def __drawChevron(self, frame, center, alpha, mirrored):
        pts = np.array([
            (0, 0),
            (self.CHEVRON_SIZE[0] // 2, 0),
            (self.CHEVRON_SIZE[0], self.CHEVRON_SIZE[1] // 2),
            (self.CHEVRON_SIZE[0] // 2, self.CHEVRON_SIZE[1]),
            (0, self.CHEVRON_SIZE[1]),
            (self.CHEVRON_SIZE[0] // 2, self.CHEVRON_SIZE[1] // 2)
        ], dtype=np.int32)

        if mirrored:
            pts[:, 0] = self.CHEVRON_SIZE[0] - pts[:, 0]
        pts[:, 0] += center[0]
        pts[:, 1] += center[1]

        overlay = frame.copy()
        cv2.fillPoly(overlay, [pts], self.CHEVRON_COLOR)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    def __pushFrame(self, frame):
        self.__drawFPS(frame)
        self.__detector.drawDetections(frame)
        self.__camera.injectSendFrame(frame)