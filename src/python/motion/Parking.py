import numpy as np
from time import sleep, time

from auxiliary.ControlBase import ControlBase
from motion.tickers.LaneFollowing import LaneHandler
from motion.tickers.ObstacleHandling import ObstacleHandler
from motion.auxiliary.SteeringTransition import SteeringTransient
from connectivity.serial_communication.SerialCommunicator import ControlModes


class ParkingMaster:
    WHEELBASE = 0.263
    SIDE_DEPTH = 0.38
    FORWARD_OFFSET = 1.25
    FIN_HEADING_DEG = -1
    EPSILON = 0.5
    STEPS_AMT = 150
    DISCR_STEP = 1e-2
    AMPLIFIER_BACKWARD = 3.5
    AMPLIFIER_FORWARD = 4.25

    UPD_PER = 0.025
    PARKING_PER = 3
    PARKING_SPEED = 18
    PARKING_ZONE_SPEED = 20
    REL_DIST_FROM_EDGE = 35
    POSITIONING_DIST = 0.5
    EXIT_BACKWARDING_DIST = 0.28
    EXIT_TRAJECT_STEP_DIST = 1.07
    EXIT_DIST = 0.85
    EXIT_STEER = 62

    ENTER_DIST = 0.55
    SPOT_SCAN_DIST = 0.52
    SCAN_PERCENTAGE = 0.2
    SCAN_START_WINDOW = (12, 42)
    FREE_SPOT_THRES = 35
    EMERG_EXIT_REL_DIST = 0.75

    CRIT_OBST_DIST = 10
    CRIT_OBST_RISK = 10
    RECOVERY_BIAS = 0.1

    def __init__(self):
        self.__control_base = ControlBase()
        self.__obstacler = ObstacleHandler()
        self.__follower = LaneHandler()
        self.__transient = SteeringTransient()

        self.__new_spot = False
        self.__spot_side = None
        self.__scan_start_dist = None
        self.__left_scan = []
        self.__right_scan = []

        self.__detect_dist = self.__control_base.machine.getDistance()
        self.__control_base.nucleo.setSpeedSetpoint(self.PARKING_ZONE_SPEED)

    def tickForSpot(self) -> bool:
        self.__tickForStateChange()
        self.__follower.tickForLane()
        self.__follower.tickForStopLine(False, 'unlimited')
        self.__obstacler.tickForObstacle(self.PARKING_ZONE_SPEED, simple=True)
        self.__passed_dist = self.__control_base.machine.getDistance() - self.__detect_dist
        edge_level = self.__control_base.stop_detector.getStopLineLevel()
        edge_properties = self.__control_base.lane_tracker.getLaneProperties()
        if ((edge_level is not None and edge_level < self.SCAN_START_WINDOW[1]
            ) and (edge_level > self.SCAN_START_WINDOW[0]
                   ) and (set(edge_properties) == {'Dashed'}
                          ) and self.__passed_dist > self.ENTER_DIST) or self.__new_spot:
            self.__new_spot = True
            return self.__processSpotConditions()
        return False

    def executeManeuver(self) -> bool:
        self.__executeStage1()
        self.__prepareTrajectory()
        self.__control_base.setParkingProcedure(True)
        self.__control_base.logger.info('Parking maneuver execution...')
        if self.__executeStage2():
            self.__executeStage3()
            self.__smartWait(self.PARKING_PER)
            self.__control_base.logger.info('Exiting parking spot')
            self.__exitFromSpot()
            self.__control_base.setParkingProcedure(False)
            return True
        self.__control_base.logger.warn('Parking failed')
        self.__control_base.setParkingProcedure(False)
        return self.__recoverToLane()

    def __processSpotConditions(self) -> bool:
        curr_dist = self.__control_base.machine.getDistance()
        if self.__scan_start_dist is None:
            self.__scan_start_dist = curr_dist
            self.__left_scan = []
            self.__right_scan = []
        if curr_dist - self.__scan_start_dist < self.SPOT_SCAN_DIST:
            self.__left_scan.append(self.__control_base.nucleo.getReadings('left distance'))
            self.__right_scan.append(self.__control_base.nucleo.getReadings('right distance'))
            return False
        self.__new_spot = False
        self.__scan_start_dist = None
        return self.__defineSpotStates()

    def __defineSpotStates(self) -> bool:
        free_spots = []
        left_avg = self.__computePessimisticAverage(self.__left_scan)
        right_avg = self.__computePessimisticAverage(self.__right_scan)
        if left_avg > self.FREE_SPOT_THRES:
            free_spots.append('Left')
        if right_avg > self.FREE_SPOT_THRES:
            free_spots.append('Right')
        if free_spots:
            if left_avg >= right_avg:
                self.__spot_side = 'Left'
            else:
                self.__spot_side = 'Right'
            self.__control_base.logger.info(f"Free parking spots: {', '.join(free_spots)}")
            return True
        self.__control_base.logger.info('No free parking spots')
        return False

    def __executeStage1(self):
        park_start_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__follower.tickForLane()
            self.__obstacler.tickForObstacle(self.PARKING_ZONE_SPEED, simple=True)
            curr_dist = self.__control_base.machine.getDistance()
            if curr_dist - park_start_dist >= self.POSITIONING_DIST:
                self.__control_base.logger.debug('Parking stage 1 finished')
                self.__obstacler.forceRelease()
                return

    def __executeStage2(self) -> bool:
        self.__control_base.corrector.disableCorrection()
        self.__control_base.nucleo.setControlMode(ControlModes.LINEAR)
        self.__control_base.nucleo.setSpeedSetpoint(-self.PARKING_SPEED)
        start_dist = self.__control_base.machine.getDistance()
        while True:
            sleep(self.UPD_PER)
            self.__tickForStateChange()
            rear_dist = self.__control_base.nucleo.getReadings('rear distance')
            passed_dist = self.__control_base.machine.getDistance() - start_dist
            steering = self.__computeSteeringAngle(passed_dist)
            self.__control_base.nucleo.sendCommand(steering)
            if passed_dist > self.__arc_lengths[-1]:
                self.__control_base.logger.debug('Parking stage 2 finished')
                return True
            if (rear_dist < self.CRIT_OBST_DIST
                ) and passed_dist < self.__arc_lengths[-1] * self.EMERG_EXIT_REL_DIST:
                self.__control_base.logger.debug(f'Rear distance: {rear_dist}')
                self.__passed_dist = passed_dist
                return False

    def __executeStage3(self):
        self.__follower.restartFollowing(self.PARKING_SPEED)
        while True:
            self.__tickForStateChange()
            self.__follower.tickForLane()
            self.__follower.tickForStopLine()
            front_risk = self.__obstacler.evaluateFrontRisk()
            edge_level = self.__control_base.stop_detector.getStopLineLevel()
            if (edge_level is not None and edge_level < self.REL_DIST_FROM_EDGE
                ) or front_risk >= self.CRIT_OBST_RISK:
                self.__control_base.logger.info('Parking finished')
                self.__fullStop()
                return

    def __exitFromSpot(self):
        self.__takeBackOnSpot()
        start_dist = self.__control_base.machine.getDistance()
        while True:
            sleep(self.UPD_PER)
            self.__tickForStateChange()
            curr_dist = self.__control_base.machine.getDistance() - start_dist
            steering = self.__computeSteeringAngle(self.EXIT_TRAJECT_STEP_DIST - curr_dist, False)
            self.__control_base.nucleo.sendCommand(steering)
            if curr_dist > self.EXIT_DIST:
                self.__control_base.logger.debug('Exiting stage 2 finished')
                self.__follower.restartFollowing(self.PARKING_ZONE_SPEED)
                self.__control_base.corrector.enableCorrection()
                return

    def __takeBackOnSpot(self):
        steering = self.EXIT_STEER if self.__spot_side == 'Right' else -self.EXIT_STEER
        self.__control_base.nucleo.setSpeedSetpoint(-self.PARKING_SPEED)
        self.__transient.performTransient(self.__follower.getLastSteering(), steering,
                                          self.PARKING_SPEED, self.EXIT_BACKWARDING_DIST)
        self.__control_base.nucleo.setSpeedSetpoint(self.PARKING_SPEED)
        self.__transient.performTransient(steering,
                                          self.__computeSteeringAngle(self.EXIT_TRAJECT_STEP_DIST, False))
        self.__control_base.logger.debug('Exiting stage 1 finished')

    def __recoverToLane(self) -> bool:
        self.__control_base.logger.info('Recovering...')
        self.__control_base.nucleo.setSpeedSetpoint(self.PARKING_SPEED)
        last_position = self.__control_base.machine.getDistance()
        while True:
            sleep(self.UPD_PER)
            self.__tickForStateChange()
            curr_dist = self.__control_base.machine.getDistance() - last_position + self.RECOVERY_BIAS
            steering = self.__computeSteeringAngle(self.__passed_dist - curr_dist, False)
            self.__control_base.nucleo.sendCommand(steering)
            if curr_dist > self.__passed_dist:
                self.__control_base.corrector.enableCorrection()
                return False

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()

    def __smartWait(self, period):
        wait_start = time()
        while time() - wait_start < period:
            sleep(self.UPD_PER)
            self.__tickForStateChange()

    def __fullStop(self):
        self.__control_base.nucleo.setControlMode(ControlModes.LINEAR)
        self.__control_base.nucleo.setSpeedSetpoint(0)
        self.__control_base.nucleo.sendCommand(0)

    def __prepareTrajectory(self):
        if self.__spot_side == 'Left':
            angle = -self.FIN_HEADING_DEG
            self.__y1 = self.SIDE_DEPTH
            self.__epsilon = self.EPSILON
        elif self.__spot_side == 'Right':
            angle = self.FIN_HEADING_DEG
            self.__y1 = -self.SIDE_DEPTH
            self.__epsilon = -self.EPSILON
        self.__x1 = -self.FORWARD_OFFSET
        self.__dy_dx1 = np.tan(np.radians(angle))
        self.__coeffs = self.__computePolynomialCoeffs()
        self.__arc_lengths, self.__x_vals = self.__splitPolynomial()

    def __computePessimisticAverage(self, scan) -> int:
        sorted_scan = np.sort(np.array(scan))
        n = max(1, int(len(sorted_scan) * self.SCAN_PERCENTAGE))
        lowest_values = sorted_scan[:n]
        return round(np.mean(lowest_values))

    def __computeHeading(self, route_position) -> float:
        x = np.interp(route_position, self.__arc_lengths, self.__x_vals)
        dy = self.__findDerivative(x)
        return -np.degrees(np.arctan(dy))

    def __computeSteeringAngle(self, route_position, backward=True):
        s_clipped = np.clip(route_position, self.DISCR_STEP, self.__arc_lengths[-1] - self.DISCR_STEP)
        theta1 = np.radians(self.__computeHeading(s_clipped - self.DISCR_STEP))
        theta2 = np.radians(self.__computeHeading(s_clipped + self.DISCR_STEP))
        curvature = (theta2 - theta1) / (2 * self.DISCR_STEP)
        amplifier = self.AMPLIFIER_BACKWARD if backward else self.AMPLIFIER_FORWARD
        return -round(amplifier * np.degrees(np.arctan(self.WHEELBASE * curvature)))

    def __computePolynomialCoeffs(self) -> np.array:
        A = np.array([
            [1, 0, 0, 0, 0, 0],
            [0, 1, 0, 0, 0, 0],
            [0, 0, 2, 0, 0, 0],
            [1, self.__x1, self.__x1**2, self.__x1**3, self.__x1**4, self.__x1**5],
            [0, 1, 2 * self.__x1, 3 * self.__x1**2, 4 * self.__x1**3, 5 * self.__x1**4],
            [0, 0, 2, 6 * self.__x1, 12 * self.__x1**2, 20 * self.__x1**3],
        ])
        B = np.array([0, 0, 0, self.__y1, self.__dy_dx1, self.__epsilon])
        return np.linalg.solve(A, B)

    def __splitPolynomial(self) -> tuple:
        x_vals = np.linspace(0, self.__x1, self.STEPS_AMT)
        dx = x_vals[1] - x_vals[0]
        dy_vals = [self.__findDerivative(x) for x in x_vals]
        arc_lengths = np.cumsum(np.sqrt(1 + np.array(dy_vals) ** 2) * abs(dx))
        return arc_lengths, x_vals

    def __findDerivative(self, x) -> float:
        return sum(i * c * x**(i - 1) for i, c in enumerate(self.__coeffs) if i > 0)

    def __del__(self):
        del self.__obstacler
        del self.__transient
        del self.__follower