from auxiliary.ControlBase import ControlBase
from connectivity.serial_communication.SerialCommunicator import ControlModes


class Aligner:
    CITY_SPEED = 25
    AMPLIFIER = 2.5

    def __init__(self):
        self.__control_base = ControlBase()
        self.__last_steering = 0

    def restartAligning(self, speed=CITY_SPEED, keep_speed=False):
        self.__control_base.logger.debug('Angle aligning started')
        self.__control_base.nucleo.setControlMode(ControlModes.HEADING_PID)
        if not keep_speed:
            self.__control_base.nucleo.setSpeedSetpoint(speed)

        self.__start_dist = self.__control_base.machine.getDistance()
        self.__forward = True if speed >= 0 else False

    def tickForAlign(self, set_angle=0):
        if self.__forward:
            steering = set_angle - self.__control_base.machine.getRelativeHeading()
        else:
            steering = self.__control_base.machine.getRelativeHeading() - set_angle
        steering = round(steering * self.AMPLIFIER)
        self.__last_steering = steering
        self.__control_base.nucleo.sendCommand(steering)

    def getPassedDistance(self) -> float:
        return self.__control_base.machine.getDistance() - self.__start_dist

    def getLastSteering(self) -> int:
        return self.__last_steering