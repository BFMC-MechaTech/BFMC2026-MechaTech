from time import time
from auxiliary.ControlBase import ControlBase
from connectivity.serial_communication.SerialCommunicator import BeepingModes


class ObstacleHandler:
    CITY_SPEED = 25
    MIN_DIST = 15
    MAX_DIST = 70
    CAUTION_DIST = 15
    TUNNEL_MAX_REL_HEIGHT = 35

    STOP_VALID_TIME = 0.2
    RELEASE_VALID_TIME = 1
    LONG_BEEP_TIMEOUT = 5

    BEEP_DEPTH = 45
    STOP_DEPTH = 30
    DEF_BEEP_RISK = 4.5
    DEF_STOP_RISK = 5.5
    TUNNEL_BIAS = 3
    SENSOR_NAMES = [
        'Front left', 'Front right', 'Left', 'Right', 'Rear', 'Upper'
    ]

    def __init__(self):
        self.__control_base = ControlBase()

        self.__stop_risk = self.DEF_STOP_RISK
        self.__beep_risk = self.DEF_BEEP_RISK
        self.__beep_flag = False
        self.__stop_detect = False
        self.__stop_active = False
        self.__stop_released = True

        self.__detect_time = time()
        self.__release_time = time()
        self.__failed_sensors = []

    def tickForObstacle(self, release_speed=CITY_SPEED, simple=False, ignore_tof=False):
        if self.__control_base.isOvertakeProcess():
            return
        if not simple:
            car = self.__control_base.object_detector.getCarStatus()
            object = self.__control_base.object_detector.getLucyStatus() or car
            depth_distance = self.__control_base.object_detector.getObstacleDistance()
        else:
            object, depth_distance = False, None

        risk = self.evaluateFrontRisk() if not ignore_tof else 0
        self.__processBeepConditions(depth_distance)
        self.__processStopConditions(risk, object, depth_distance)
        self.__processClearConditions(risk, object, depth_distance)

        self.__validateRelease(release_speed)
        self.__handleMalfunctions()

    def blockForObstacle(self, release_speed=CITY_SPEED):
        self.tickForObstacle(release_speed)
        while self.__stop_active:
            self.tickForObstacle(release_speed)

    def forceRelease(self, release_speed=CITY_SPEED):
        self.__stop_detect, self.__stop_active = False, False
        self.__beep_flag = False
        self.__stop_released = True
        self.__control_base.nucleo.setBeep(BeepingModes.OFF)
        if release_speed is not None:
            self.__control_base.nucleo.setSpeedSetpoint(release_speed)

    def evaluateFrontRisk(self) -> float:
        tof_dists = self.__control_base.nucleo.getReadings(['front left distance', 'front right distance'])
        valid_dists = [dist for dist in tof_dists if dist > 0]
        if not len(valid_dists):
            return 0
        if len(valid_dists) == 1:
            fused_distance = valid_dists[0]
        else:
            sensor_diff = abs(tof_dists[0] - tof_dists[1])
            if sensor_diff > self.CAUTION_DIST:
                fused_distance = min(tof_dists)
            else:
                fused_distance = sum(tof_dists) / 2
        risk = (1 - (fused_distance - self.MIN_DIST
                     ) / (self.MAX_DIST - self.MIN_DIST)) * 10
        return round(max(min(risk, 10), 0), 1)

    def processTunnelState(self):
        upper_dist = self.__control_base.nucleo.getReadings('upper distance')
        if upper_dist > 0 and upper_dist < self.TUNNEL_MAX_REL_HEIGHT:
            self.__setRisks(True)
            return
        self.__setRisks()

    def __setRisks(self, tunnel=False):
        if not tunnel and self.__stop_risk != self.DEF_STOP_RISK:
            self.__control_base.logger.info('Tunnel passed')
            self.__stop_risk = self.DEF_STOP_RISK
            self.__beep_risk = self.DEF_BEEP_RISK
        elif tunnel and self.__stop_risk != self.DEF_STOP_RISK + self.TUNNEL_BIAS:
            self.__control_base.logger.info('Tunnel navigation')
            self.__stop_risk = self.DEF_STOP_RISK + self.TUNNEL_BIAS
            self.__beep_risk = self.DEF_BEEP_RISK + self.TUNNEL_BIAS

    def __processStopConditions(self, risk, object, depth_distance):
        if self.__hasDepth(depth_distance) and depth_distance <= self.STOP_DEPTH:
            self.__stop_detect = True
            if not self.__stop_active:
                self.__control_base.logger.info('Blocking obstacle in front')
                self.__control_base.nucleo.setSpeedSetpoint(0)
                self.__stop_active = True
            return
        if (risk > self.__stop_risk or object) and not self.__stop_detect:
            self.__detect_time = time()
            self.__stop_detect = True
        elif (self.__stop_detect and not self.__stop_active
              ) and time() - self.__detect_time > self.STOP_VALID_TIME:
            self.__control_base.logger.warn('Obstacle emergency stop')
            self.__control_base.nucleo.setSpeedSetpoint(0)
            self.__stop_active = True

    def __processBeepConditions(self, depth_distance):
        if self.__stop_detect and time() - self.__detect_time > self.LONG_BEEP_TIMEOUT:
            self.__control_base.nucleo.setBeep(BeepingModes.LONG)
            self.__detect_time = time()
        if self.__hasDepth(depth_distance) and depth_distance < self.BEEP_DEPTH:
            crosswalk = self.__control_base.lane_tracker.getCrosswalkStatus()
            sign = str(self.__control_base.object_detector.getSign())
            if (not (sign == 'Crosswalk' or (crosswalk and sign == 'None'))
                    and not self.__beep_flag):
                self.__control_base.logger.info('Obstacle detected')
                self.__control_base.nucleo.setBeep(BeepingModes.SHORT)
                self.__beep_flag = True

    def __processClearConditions(self, risk, object, depth_distance):
        if risk <= self.__beep_risk and not object and (
            not self.__hasDepth(depth_distance) and (self.__beep_flag or self.__stop_detect)):
            self.__release_time = time()
            self.__stop_released = False
            self.__stop_detect = False
            self.__beep_flag = False

    def __validateRelease(self, release_speed):
        if (not self.__stop_released and not self.__stop_detect
            ) and time() - self.__release_time > self.RELEASE_VALID_TIME:
            self.__control_base.logger.info('Obstacle vanished')
            self.__control_base.nucleo.setBeep(BeepingModes.OFF)
            self.__control_base.nucleo.setSpeedSetpoint(release_speed)
            self.__control_base.nucleo.sendCommand()
            self.__stop_released = True
            self.__stop_active = False

    def __handleMalfunctions(self):
        dists = self.__control_base.nucleo.getReadings([
            'front left distance',
            'front right distance',
            'left distance',
            'right distance',
            'rear distance',
            'upper distance'
        ])
        for index, value in enumerate(dists):
            sensor = self.SENSOR_NAMES[index]
            if value < 0 and sensor not in self.__failed_sensors:
                self.__failed_sensors.append(sensor)
                self.__control_base.logger.warn(f'{sensor} sensor is inactive')
            elif value > 0 and sensor in self.__failed_sensors:
                self.__failed_sensors.remove(sensor)
                self.__control_base.logger.warn(f'{sensor} sensor is back operational')

    def __hasDepth(self, depth_distance) -> bool:
        return depth_distance is not None