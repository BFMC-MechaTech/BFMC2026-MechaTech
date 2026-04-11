from auxiliary.ControlBase import ControlBase
from connectivity.serial_communication.SerialCommunicator import ControlModes


class LaneHandler:
    CITY_SPEED = 25
    ITER_BETWEEN_OPT = 50
    ORBIT_STABLE = 2

    def __init__(self):
        self.__control_base = ControlBase()
        self.__last_steering = 0
        self.__passed_iterations = 0
        self.__augmented = False

    def restartFollowing(self, speed=CITY_SPEED, center_offset=0):
        self.__passed_iterations = 0
        self.__control_base.logger.info('Lane following')
        self.__control_base.lane_tracker.resetSticking(center_offset)
        self.__control_base.nucleo.setControlMode(ControlModes.LANE_PID)
        if speed is not None:
            self.__control_base.nucleo.setSpeedSetpoint(speed)

    def tickForLane(self, adherence='best', default=0, lean=0,
                    opt_block=False, thick_lines=False, exits_counting=False):
        lane_frame = self.__control_base.camera.generateLaneFrame()
        self.__tickForOptimization(opt_block, lane_frame, thick_lines)
        if exits_counting:
            self.__control_base.exits_tracker.updateExitsCount(lane_frame)
            exits_count = self.__control_base.exits_tracker.getExitsCount()
        strict_assign = True if exits_counting and exits_count >= self.ORBIT_STABLE else False
        steering = self.__control_base.lane_tracker.computeRawSteering(lane_frame,
                                                                       adherence,
                                                                       default,
                                                                       thick_lines,
                                                                       strict_assign)
        steering = min(max(steering + lean, -100), 100)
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