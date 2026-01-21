from time import time


class ObstacleSpeedEstimator:
    MAX_SPEED = 0.15

    def __init__(self):
        self.__prev_depth = None
        self.__prev_time = None
        self.__speed = None

    def update(self, depth, ego_speed):
        now = time()
        if depth is None:
            self.__resetTemporalState()
            return
        if self.__prev_depth is None:
            self.__initTemporalState(depth, now)
            return

        relative_speed = self.__computeRelativeSpeed(depth, now)
        self.__speed = min(self.MAX_SPEED, max(0, relative_speed + ego_speed / 100))
        self.__updateTemporalState(depth, now)

    def getSpeed(self):
        return self.__speed

    def __initTemporalState(self, depth, timestamp):
        self.__prev_depth = depth
        self.__prev_time = timestamp

    def __updateTemporalState(self, depth, timestamp):
        self.__prev_depth = depth
        self.__prev_time = timestamp

    def __resetTemporalState(self):
        self.__prev_depth = None
        self.__prev_time = None
        self.__speed = None

    def __computeRelativeSpeed(self, depth, curr_time) -> float:
        dt = curr_time - self.__prev_time
        ddepth_m = (depth - self.__prev_depth) / 1000
        return ddepth_m / dt