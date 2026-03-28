from auxiliary.ControlBase import ControlBase
from connectivity.serial_communication.SerialCommunicator import ControlModes


class LaneHandler:
    CITY_SPEED = 25
    ITER_BETWEEN_OPT = 50
    CRIT_SPOT = (19.87, 12.54)
    CRIT_SPOT_RADIUS = 0.12

    def __init__(self):
        self.__control_base = ControlBase()
        self.__last_steering = 0
        self.__passed_iterations = 0
        self.__augmented = False

    def restartFollowing(self, speed=CITY_SPEED):
        self.__passed_iterations = 0
        self.__control_base.logger.info('Lane following')
        self.__control_base.lane_tracker.resetSticking()
        self.__control_base.nucleo.setControlMode(ControlModes.LANE_PID)
        if speed is not None:
            self.__control_base.nucleo.setSpeedSetpoint(speed)

    def tickForLane(self, adherence='best', default=0, lean=0,
                    opt_block=False, thick_lines=False, exits_counting=False):
        lane_frame = self.__control_base.camera.generateLaneFrame()
        self.__tickForOptimization(opt_block, lane_frame, thick_lines)
        missing_lines_spot = self.__isMissingLinesSpot()
        if exits_counting:
            self.__control_base.exits_tracker.updateExitsCount(lane_frame)
        steering = self.__control_base.lane_tracker.computeRawSteering(lane_frame,
                                                                       adherence,
                                                                       default,
                                                                       thick_lines,
                                                                       missing_lines_spot)
        steering = min(max(steering + lean, -95), 95)
        self.__control_base.nucleo.sendCommand(steering)
        if not self.__augmented:
            self.__applyAugmentations()
        self.__augmented = False
        self.__last_steering = steering

    def tickForStopLine(self, bounded=True, condition='both') -> bool:
        lane_frame = self.__control_base.camera.generateLaneFrame()
        if not bounded:
            arguments = (lane_frame,)
        else:
            lane_bounds = self.__control_base.lane_tracker.getLaneCentroids()
            arguments = (lane_frame, lane_bounds, condition)
        status = self.__control_base.stop_detector.computeStopLineStatus(*arguments)
        self.__applyAugmentations(bounded)
        self.__augmented = True
        return status

    def getLastSteering(self) -> int:
        return self.__last_steering

    def __isMissingLinesSpot(self):
        x, y = self.__control_base.machine.getPosition()
        if (x - self.CRIT_SPOT[0]) ** 2 + (y - self.CRIT_SPOT[1]) ** 2 < self.CRIT_SPOT_RADIUS ** 2:
            return True
        return False

    def __tickForOptimization(self, block, frame, thick_lines):
        if block:
            return
        self.__passed_iterations += 1
        if self.__passed_iterations > self.ITER_BETWEEN_OPT:
            self.__control_base.lane_tracker.optimizeProminence(frame, thick_lines)
            self.__passed_iterations = 0

    def __applyAugmentations(self, bounded_stop_line=True):
        frame = self.__control_base.camera.generateFullFrame()
        self.__control_base.lane_tracker.drawLines(frame)
        self.__control_base.lane_tracker.drawCentroids(frame)
        if bounded_stop_line:
            self.__control_base.stop_detector.drawStopLine(frame)
        else:
            self.__control_base.stop_detector.drawCrossLines(frame)
        lane_fps = self.__control_base.lane_tracker.getFPS()
        self.__control_base.augmentator.trigAugmentation(frame, lane_fps)