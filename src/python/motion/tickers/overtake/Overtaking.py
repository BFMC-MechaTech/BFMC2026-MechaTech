import numpy as np
from time import time, sleep

from auxiliary.ControlBase import ControlBase
from motion.tickers.LaneFollowing import LaneHandler
from motion.auxiliary.SpeedTransition import SpeedTransient
from motion.auxiliary.SteeringTransition import SteeringTransient
from motion.tickers.overtake.QuinticTrajectory import QuinticSteeringSegment
from connectivity.serial_communication.SerialCommunicator import ControlModes


class OvertakeHandler:
    CITY_SPEED = 25
    UPD_PER = 0.025

    SWITCH_STEER = 75
    MAX_SAFE_RISK = 4.5
    BACKWARD_SPEED = -5

    GOAROUND_DISTANCE = 0.65
    MIDDLE_POINT_OFFSET = 0.45
    INITIAL_HEADING = 2
    CUT_OFF_DISTANCE = 0.12

    CATCH_CAR_MAX_DIST = 3
    CATCH_UNDEF_DIST = 0.75
    THRES_DIST_TO_SIDE_CAR = 35
    HYSTERESIS_TIME_CAPTURE = 0.85
    HYSTERESIS_TIME_LOSE = 0.45

    def __init__(self, obstacler, start_safe_dist=None, finish_safe_dist=None):
        self.__control_base = ControlBase()
        self.__obstacler = obstacler
        self.__start_safe_dist = start_safe_dist
        self.__finish_safe_dist = finish_safe_dist

        dy_endpoints = np.tan(np.radians(self.INITIAL_HEADING))
        self.__fixed_segment = QuinticSteeringSegment(0, 0, dy_endpoints,
                                                      self.GOAROUND_DISTANCE, self.MIDDLE_POINT_OFFSET, 0)

        self.__count_start_dist = self.__control_base.machine.getDistance()
        self.__side_car_detected = False
        self.__side_car_captured = False
        self.__interrupted = False
        self.__detect_time = time()

    def blockForOvertake(self, speed=CITY_SPEED):
        permission = self.__obstacler.processOvertakeState()
        curr_dist = self.__control_base.machine.getDistance()
        lines_properties = self.__control_base.lane_tracker.getLaneProperties()
        safe_dist = self.__start_safe_dist is None or curr_dist - self.__count_start_dist <= self.__start_safe_dist
        if safe_dist and permission and lines_properties == ['Dashed', 'Continuous']:
            lazy_lucy = self.__control_base.object_detector.getLucyStatus()
            car = self.__control_base.object_detector.getCarStatus()
            self.__catch_dist = self.CATCH_CAR_MAX_DIST if car else self.CATCH_UNDEF_DIST
            self.__control_base.logger.info('Overtaking...')
            self.__performOvertake(speed, lazy_lucy)

    def isInterruptedOvertake(self) -> bool:
        return self.__interrupted

    def __performOvertake(self, speed, lazy_lucy):
        self.__follower = LaneHandler()
        self.__transient = SteeringTransient()

        self.__control_base.corrector.disableCorrection()
        self.__verifySafePosition(speed)
        if not lazy_lucy:
            self.__executeLaneSwitch(-self.SWITCH_STEER, speed)
            if speed != self.CITY_SPEED:
                self.__control_base.corrector.enableCorrection(True)
            self.__catchUpWithVehicle()
            curr_dist = self.__control_base.machine.getDistance()
            if self.__finish_safe_dist is None or curr_dist - self.__count_start_dist <= self.__finish_safe_dist:
                self.__control_base.corrector.disableCorrection()
                self.__executeLaneSwitch(self.SWITCH_STEER, speed)
                self.__interrupted = False
            else:
                self.__interrupted = True
        else:
            self.__goAroundLucy(speed)
        self.__control_base.corrector.enableCorrection(True if speed != self.CITY_SPEED else False)
        self.__obstacler.forceRelease(None)
        self.__side_car_captured = False

    def __verifySafePosition(self, speed):
        risk = self.__obstacler.evaluateFrontRisk()
        self.__control_base.nucleo.setControlMode(ControlModes.MANUAL)
        if risk > self.MAX_SAFE_RISK:
            self.__control_base.logger.info('Too close to overtake. Adapting...')
            passive_speed_sign = 1 if speed == self.CITY_SPEED else -1
            self.__obstacler.forceRelease(passive_speed_sign * self.BACKWARD_SPEED)
            last_steering = self.__follower.getLastSteering()
            self.__transient.performTransient(last_steering, 0, self.BACKWARD_SPEED)
            self.__control_base.nucleo.sendCommand()
            while True:
                sleep(self.UPD_PER)
                if self.__obstacler.evaluateFrontRisk() < self.MAX_SAFE_RISK:
                    break
        self.__control_base.nucleo.setSpeedSetpoint(speed)

    def __goAroundLucy(self, speed):
        self.__control_base.nucleo.setSpeedSetpoint(self.CITY_SPEED)
        start_dist = self.__control_base.machine.getDistance()
        while True:
            sleep(self.UPD_PER)
            self.__tickForExit()
            passed_dist = self.__control_base.machine.getDistance() - start_dist
            steering = self.__fixed_segment.computeSteeringAngle(passed_dist)
            self.__control_base.nucleo.sendCommand(steering)
            if passed_dist >= self.__fixed_segment.path_length - self.CUT_OFF_DISTANCE:
                if speed != self.CITY_SPEED:
                    SpeedTransient(final_speed=speed)
                self.__transient.performTransient(steering, self.SWITCH_STEER, speed)
                self.__fixedSteeringObserve(1)
                self.__follower.restartFollowing(None)
                return

    def __catchUpWithVehicle(self):
        self.__control_base.logger.info('Lane following')
        init_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForExit()
            self.__follower.tickForLane(adherence='right')
            passed_dist = self.__control_base.machine.getDistance() - init_dist
            right_dist = self.__control_base.nucleo.getReadings('right distance')
            self.__processCaptureConditions(right_dist)
            if self.__processLoseConditions(right_dist) or passed_dist > self.__catch_dist:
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
        final_steering = steering + (-1 if steering > 0 else 1) * (speed - self.CITY_SPEED)
        self.__transient.performTransient(last_steering, final_steering, speed)
        self.__fixedSteeringObserve(steering, True if speed != self.CITY_SPEED else False)
        self.__control_base.nucleo.setControlMode(ControlModes.LANE_PID)

    def __fixedSteeringObserve(self, steering, highway):
        while True:
            self.__tickForExit()
            lane_frame = self.__control_base.camera.generateLaneFrame()
            self.__control_base.lane_tracker.resetSticking(True)
            self.__control_base.lane_tracker.computeRawSteering(lane_frame, thick_lines=highway)
            lines_properties = self.__control_base.lane_tracker.getLaneProperties()
            if steering < 0:
                match = lines_properties[1] == 'Dashed'
            else:
                match = lines_properties == ['Dashed', 'Continuous']
            if match:
                self.__control_base.logger.debug('Matching lane found')
                return

    def __tickForExit(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()

    def __del__(self):
        del self.__obstacler
        del self.__follower
        del self.__transient