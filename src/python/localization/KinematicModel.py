import math
import threading
from time import time, sleep
from enum import Enum

class Directions(Enum):
    NORTH = 0
    EAST = 1
    SOUTH = 2
    WEST = 3


class KinematicModel:
    WHEELBASE = 0.263
    KALMAN_Q = 0.6  # Process noise covariance
    KALMAN_R = 0.4  # Measurement noise covariance
    SLOPE_TO_HEADING_COEF = 1.85

    IMU_WORK_ACK = 5
    IMU_FAIL_ACK = 25
    UPD_PER = 0.025

    def __init__(self, nucleo, logger):
        self.__nucleo = nucleo
        self.__logger = logger

        self.__x, self.__y = 0, 0
        self.__heading = 0
        self.__distance = 0

        self.__initial_dir = Directions.NORTH
        self.__heading_corr = 0

        self.__state_lock = threading.Lock()
        self.__state_machine_thread = threading.Thread(target=self.__updateState)
        self.__state_machine_running = True
        self.__last_state_update = time()
        self.__P = 1.0  # Initial estimate covariance

        self.__imu_working = False
        self.__imu_failed = False

    def startStateMachine(self):
        self.__logger.debug('State machine thread started')
        self.__state_machine_thread.start()

    def stopStateMachine(self):
        self.__state_machine_running = False
        self.__state_machine_thread.join()
        self.__logger.debug('State machine thread closed')

    def initializeStartingPoint(self, direction, coordinates):
        self.__x, self.__y = coordinates
        self.__initial_dir = direction
        if direction == Directions.EAST: self.__heading = math.radians(90)
        elif direction == Directions.SOUTH: self.__heading = math.radians(180)
        elif direction == Directions.WEST: self.__heading = math.radians(-90)
        self.__logger.debug(f'Coordinates initialized to ({round(self.__x,2)}, {round(self.__y,2)})')
        self.__logger.debug(f'Direction initialized to {direction.name}')

    def injectRelativeHeading(self, injected_slope=None):
        with self.__state_lock:
            if injected_slope is not None:
                injected_angle = injected_slope * self.SLOPE_TO_HEADING_COEF
                self.__updateAngleCorrection(injected_angle)
                if not self.__imu_working:
                    return
            self.__heading = self.__getAbsoluteAngle()

    def injectCoordinates(self, coordinates):
        if coordinates is not None:
            with self.__state_lock:
                self.__x = coordinates[0]
                self.__y = coordinates[1]

    def getPosition(self) -> tuple:
        with self.__state_lock:
            return round(self.__x, 2), round(self.__y, 2)

    def getHeadingRad(self) -> float:
        with self.__state_lock:
            return self.__heading

    def getHeadingDeg(self, locked=True) -> int:
        if locked:
            with self.__state_lock:
                return round(math.degrees(self.__heading))
        return round(math.degrees(self.__heading))

    def getRelativeHeading(self, locked=True) -> int:
        angle = self.getHeadingDeg(locked)
        if -135 < angle <= -45: return angle + 90
        elif -45 < angle <= 45: return angle
        elif 45 < angle <= 135: return angle - 90
        return angle - 180 if angle > 0 else angle + 180

    def getDirection(self) -> Directions:
        angle = self.getHeadingDeg()
        if -45 < angle <= 45: return Directions.NORTH
        elif 45 < angle <= 135: return Directions.EAST
        elif -135 < angle <= -45: return Directions.WEST
        return Directions.SOUTH

    def getDistance(self) -> float:
        with self.__state_lock:
            return round(self.__distance, 2)

    def __updateState(self):
        while self.__state_machine_running:
            sleep(self.UPD_PER)
            velocity, steering = self.__nucleo.getReadings(['measured speed', 'applied steering'])
            steering = math.radians(steering)
            velocity /= 100

            with self.__state_lock:
                self.__bicycleEstimate(velocity, steering)

                if not self.__imu_working and not self.__imu_failed:
                    raw_rel_angle = self.__nucleo.getReadings('relative angle')
                    if abs(raw_rel_angle) > self.IMU_WORK_ACK:
                        if not self.__imu_working:
                            self.__logger.debug('IMU sensor is active')
                        self.__imu_working = True
                    else:
                        heading = self.getRelativeHeading(False)
                        if abs(heading) >= self.IMU_FAIL_ACK:
                            self.__logger.warn('IMU sensor failed to initialize properly. '
                                               'Continuing with kinematic model only')
                            self.__imu_failed = True

                if self.__imu_working:
                    self.__kalmanCorregate(self.__getAbsoluteAngle())
                self.__heading = self.__normalizeAngle(self.__heading)

    def __updateAngleCorrection(self, theoretical_angle):
        if self.__imu_working:
            self.__heading_corr = -self.__nucleo.getReadings('relative angle') - theoretical_angle
            return
        self.__heading_corr = -self.getRelativeHeading(False) - theoretical_angle
        self.__heading += math.radians(self.__heading_corr)

    def __getAbsoluteAngle(self) -> float:
        direction, rel_angle = self.__nucleo.getReadings(['direction', 'relative angle'])
        dir_enum = Directions((direction + self.__initial_dir.value) % 4)

        if dir_enum == Directions.NORTH: absolute_angle = rel_angle
        elif dir_enum == Directions.EAST: absolute_angle = rel_angle + 90
        elif dir_enum == Directions.SOUTH: absolute_angle = rel_angle + 180
        else: absolute_angle = rel_angle + 270

        absolute_angle += self.__heading_corr
        return math.radians((absolute_angle + 180) % 360 - 180)

    def __normalizeAngle(self, angle) -> float:
        return (angle + math.pi) % (2 * math.pi) - math.pi

    def __getElapsedTime(self) -> float:
        current_time = time()
        dt = current_time - self.__last_state_update
        self.__last_state_update = current_time
        return dt

    def __bicycleEstimate(self, velocity, steering):
        dt = self.__getElapsedTime()
        self.__distance += abs(velocity) * dt
        self.__x += velocity * math.sin(self.__heading) * dt
        self.__y += velocity * math.cos(self.__heading) * dt
        self.__heading += (velocity / self.WHEELBASE) * math.tan(steering) * dt

    def __kalmanCorregate(self, imu_heading):
        K = self.__P / (self.__P + self.KALMAN_R)
        self.__heading = self.__heading + K * (imu_heading - self.__heading)
        self.__P = (1 - K) * self.__P + self.KALMAN_Q