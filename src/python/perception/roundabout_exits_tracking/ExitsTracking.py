import numpy as np
from scipy.signal import find_peaks


class ExitsTracker:
    RAY_SHIFT = 5
    PEAK_WIDTH = [2, 10]
    PEAK_PROMINENCE = 65
    PEAK_PERIOD = 5

    ARC_MIN_CONTIN = 90
    USEFUL_TURN = 10

    def __init__(self, roi_shape, logger):
        self.__logger = logger
        self.__width = roi_shape[0]
        self.__height = roi_shape[1]

        self.__center = roi_shape[0] >> 1
        self.reset()

    def updateExitsCount(self, grayscale_frame):
        if self.__getVectorPeak(grayscale_frame):
            self.__arc_contin += 1
        elif self.__arc_contin >= self.ARC_MIN_CONTIN:
            self.__turn_noise += 1
            self.__logger.bang(self.__turn_noise)
            if self.__turn_noise >= self.USEFUL_TURN:
                self.__exit_count += 1
                self.__logger.info(f'Exit number {self.__exit_count} detected')
                self.__arc_contin = 0
                self.__turn_noise = 0
        else: self.__arc_contin = 0

    def getExitsCount(self) -> int:
        return self.__exit_count

    def reset(self):
        self.__arc_contin = self.ARC_MIN_CONTIN
        self.__turn_noise = 0
        self.__exit_count = 0

    def __getVectorPeak(self, frame_grayscale) -> bool:
        vector = []
        x, y = self.__center - self.RAY_SHIFT, self.__height - 1
        while x < self.__width and y >= 0:
            vector.append(frame_grayscale[y, x])
            x, y = x + 1, y - 1
        return self.__getSlicePeakStatus(np.array(vector))

    def __getSlicePeakStatus(self, slice) -> bool:
        _, props = find_peaks(slice,
            width=self.PEAK_WIDTH,
            prominence=self.PEAK_PROMINENCE,
            distance=self.PEAK_PERIOD
        )
        return True if len(props['left_ips']) else False