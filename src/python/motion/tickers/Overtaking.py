from time import time, sleep

from auxiliary.ControlBase import ControlBase
from motion.tickers.LaneFollowing import LaneHandler
from motion.auxiliary.SteeringTransition import SteeringTransient
from connectivity.serial_communication.SerialCommunicator import ControlModes


class OvertakeHandler:
    DEFAULT_SPEED = 30
    UPD_PER = 0.025

    SWITCH_MATCH_COUNT = 5
    SWITCH_MATCH_COUNT_LOOSE = 3
    SWITCH_STEER = 75
    POST_SWITCH_LEAN = 35
    POST_SWITCH_TRACKING_DIST = 0.35
    MIN_START_DIST = 37
    MAX_START_RISK = 4.5
    BACKWARD_SPEED = -5

    CATCH_CAR_MAX_DIST = 2.5
    THRES_DIST_TO_SIDE_CAR = 35
    HYSTERESIS_TIME_CAPTURE = 0.35
    HYSTERESIS_TIME_LOSE = 0.45

    def __init__(self, obstacler, finish_safe_dist=None):
        self.__control_base = ControlBase()
        self.__obstacler = obstacler
        self.__finish_safe_dist = finish_safe_dist

        self.__count_start_dist = self.__control_base.machine.getDistance()
        self.__side_car_detected = False
        self.__side_car_captured = False
        self.__interrupted = False
        self.__detect_time = time()

    def blockForOvertake(self, speed=DEFAULT_SPEED):
        if not self.__control_base.object_detector.getCarStatus():
            return
        lines_properties = self.__control_base.lane_tracker.getLaneProperties()
        if lines_properties == ['Dashed', 'Continuous']:
            self.__control_base.setOvertakeProcess(True)
            distance = self.__control_base.object_detector.getObstacleDistance()
            if self.__hasDepth(distance):
                self.__control_base.logger.info('Overtaking...')
                self.__performOvertake(speed)

    def isInterruptedOvertake(self) -> bool:
        return self.__interrupted

    def __performOvertake(self, speed):
        self.__follower = LaneHandler()
        self.__transient = SteeringTransient()

        if self.__control_base.object_detector.isFastMode():
            self.__control_base.object_detector.switchDetectionMode()
        self.__switchToAdjacentLane(speed)
        self.__catchUpWithVehicle(speed)
        self.__switchBackToOriginalLane(speed)

    def __switchToAdjacentLane(self, speed):
        self.__control_base.corrector.disableCorrection()
        self.__verifySafePosition(speed)
        self.__executeLaneSwitch(-self.SWITCH_STEER, speed)
        if speed != self.DEFAULT_SPEED:
            self.__control_base.corrector.enableCorrection(True)

    def __switchBackToOriginalLane(self, speed):
        curr_dist = self.__control_base.machine.getDistance()
        if self.__finish_safe_dist is None or curr_dist - self.__count_start_dist <= self.__finish_safe_dist:
            self.__control_base.corrector.disableCorrection()
            self.__executeLaneSwitch(self.SWITCH_STEER, speed)
            self.__interrupted = False
        else:
            self.__interrupted = True
        self.__control_base.corrector.enableCorrection(True if speed != self.DEFAULT_SPEED else False)
        self.__control_base.setOvertakeProcess(False)
        self.__obstacler.forceRelease(None)
        self.__side_car_captured = False

    def __verifySafePosition(self, speed):
        risk = self.__obstacler.evaluateFrontRisk()
        distance = self.__control_base.object_detector.getObstacleDistance()
        self.__control_base.nucleo.setControlMode(ControlModes.LINEAR)
        if self.__hasDepth(distance) and distance < self.MIN_START_DIST or (
            not self.__hasDepth(distance) and risk > self.MAX_START_RISK):
            self.__performSafetyRetreat(speed)
            self.__waitForEnoughSpace()
        self.__control_base.nucleo.setSpeedSetpoint(speed)

    def __performSafetyRetreat(self, speed):
        self.__control_base.logger.info('Too close to overtake. Adapting...')
        passive_speed_sign = 1 if speed == self.DEFAULT_SPEED else -1
        self.__obstacler.forceRelease(passive_speed_sign * self.BACKWARD_SPEED)

        last_steering = self.__follower.getLastSteering()
        self.__transient.performTransient(last_steering, 0, self.BACKWARD_SPEED)
        self.__control_base.nucleo.sendCommand()

    def __waitForEnoughSpace(self):
        while True:
            sleep(self.UPD_PER)
            distance = self.__control_base.object_detector.getObstacleDistance()
            if self.__hasDepth(distance):
                if distance > self.MIN_START_DIST:
                    break
                continue
            risk = self.__obstacler.evaluateFrontRisk()
            if risk < self.MAX_START_RISK:
                break

    def __catchUpWithVehicle(self, speed):
        self.__control_base.logger.info('Lane following')
        highway = True if speed != self.DEFAULT_SPEED else False
        init_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__follower.tickForLane(thick_lines=highway)
            passed_dist = self.__control_base.machine.getDistance() - init_dist
            right_dist = self.__control_base.nucleo.getReadings('right distance')
            self.__processCaptureConditions(right_dist)
            if self.__processLoseConditions(right_dist) or passed_dist > self.CATCH_CAR_MAX_DIST:
                return

    def __processCaptureConditions(self, dist):
        if not self.__side_car_captured:
            if not self.__side_car_detected and dist < self.THRES_DIST_TO_SIDE_CAR:
                self.__detect_time = time()
                self.__side_car_detected = True
            elif self.__side_car_detected and time() - self.__detect_time > self.HYSTERESIS_TIME_CAPTURE:
                self.__control_base.logger.info('Side car captured')
                self.__side_car_captured = True
            elif dist > self.THRES_DIST_TO_SIDE_CAR:
                self.__side_car_detected = False

    def __processLoseConditions(self, dist) -> bool:
        if self.__side_car_captured:
            if self.__side_car_detected and dist > self.THRES_DIST_TO_SIDE_CAR:
                self.__detect_time = time()
                self.__side_car_detected = False
            elif not self.__side_car_detected and time() - self.__detect_time > self.HYSTERESIS_TIME_LOSE:
                self.__control_base.logger.info('Side car lost')
                return True
            elif dist < self.THRES_DIST_TO_SIDE_CAR:
                self.__side_car_detected = True
        return False

    def __executeLaneSwitch(self, steering, speed):
        self.__control_base.logger.info('Switching lane')
        last_steering = self.__follower.getLastSteering()
        final_steering = steering + (-1 if steering > 0 else 1) * (speed - self.DEFAULT_SPEED)
        self.__transient.performTransient(last_steering, final_steering, speed)
        self.__fixedSteeringObserve(steering, True if speed != self.DEFAULT_SPEED else False)
        self.__control_base.nucleo.setControlMode(ControlModes.LANE_PID)
        self.__postSwitchTracking(steering, True if speed != self.DEFAULT_SPEED else False)

    def __fixedSteeringObserve(self, steering, highway):
        match_count = 0
        match_thres = self.SWITCH_MATCH_COUNT if highway else self.SWITCH_MATCH_COUNT_LOOSE
        while True:
            self.__tickForStateChange()
            lane_frame = self.__control_base.camera.generateLaneFrame()
            self.__control_base.lane_tracker.resetSticking(silent=True)
            self.__control_base.lane_tracker.computeRawSteering(lane_frame, thick_lines=highway)
            lines_properties = self.__control_base.lane_tracker.getLaneProperties()
            if steering < 0:
                raw_match = lines_properties[1] == 'Dashed'
            else:
                raw_match = lines_properties == ['Dashed', 'Continuous']
            match_count = match_count + 1 if raw_match else 0
            current_thres = match_thres
            if steering < 0 and not highway and lines_properties[0] != 'Continuous':
                current_thres = self.SWITCH_MATCH_COUNT
            if match_count >= current_thres:
                self.__control_base.logger.debug('Matching lane found')
                return

    def __postSwitchTracking(self, steering, highway):
        to_left_lane = True if steering < 0 else False
        lean = self.POST_SWITCH_LEAN if to_left_lane else -self.POST_SWITCH_LEAN
        adherence = 'right' if to_left_lane else 'left'
        init_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__follower.tickForLane(adherence=adherence, default=lean, lean=lean,
                                        opt_block=True, thick_lines=highway)
            passed_dist = self.__control_base.machine.getDistance() - init_dist
            if passed_dist >= self.POST_SWITCH_TRACKING_DIST:
                return

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()

    def __hasDepth(self, depth_distance) -> bool:
        return depth_distance is not None

    def __del__(self):
        del self.__follower
        del self.__transient