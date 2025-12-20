from connectivity.serial_communication.SerialCommunicator import ControlModes
from enum import Enum


class ControlKeys(Enum):
    FORWARD = 0
    BACKWARD = 1
    LEFT = 2
    RIGHT = 3


class ManualController:
    MAX_SPEED = 45
    MAX_SPEED_REV = -25
    MAX_STEERING = 100
    SPEED_STEP = 3
    STEERING_STEP = 8

    def __init__(self, control_base, logger):
        self.__control_base = control_base
        self.__logger = logger
        self.__speed = 0
        self.__steering = 0

    def updateCommands(self, keys):
        for key in keys:
            if key == ControlKeys.FORWARD:
                self.__speed += self.SPEED_STEP
            elif key == ControlKeys.BACKWARD:
                self.__speed -= self.SPEED_STEP
            elif key == ControlKeys.LEFT:
                self.__steering -= self.STEERING_STEP
            elif key == ControlKeys.RIGHT:
                self.__steering += self.STEERING_STEP
        self.__clampControls()
        self.__sendSetpoints()

    def enableManualControl(self):
        self.__last_speed = self.__control_base.nucleo.getSpeedSetpoint()
        self.__last_control_mode = ControlModes(self.__control_base.nucleo.getControlMode())
        self.__control_base.corrector.disableCorrection()
        self.__control_base.nucleo.setControlMode(ControlModes.MANUAL)
        self.__control_base.nucleo.setSpeedSetpoint(0)
        self.__control_base.nucleo.sendCommand()
        self.__logger.info('Manual control enabled')

    def enableAutonomousNavigation(self):
        self.__control_base.corrector.enableCorrection()
        self.__control_base.nucleo.setSpeedSetpoint(self.__last_speed)
        self.__control_base.nucleo.setControlMode(self.__last_control_mode)
        self.__control_base.nucleo.sendCommand()
        self.__logger.info('Autonomous navigation enabled')
        self.__speed = 0
        self.__steering = 0

    def __sendSetpoints(self):
        self.__control_base.nucleo.setSpeedSetpoint(self.__speed)
        self.__control_base.nucleo.sendCommand(self.__steering)

    def __clampControls(self):
        self.__speed = max(self.MAX_SPEED_REV, min(self.__speed, self.MAX_SPEED))
        self.__steering = max(-self.MAX_STEERING, min(self.__steering, self.MAX_STEERING))