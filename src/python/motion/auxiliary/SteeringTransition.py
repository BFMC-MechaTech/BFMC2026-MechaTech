from time import sleep
from auxiliary.ControlBase import ControlBase
from connectivity.serial_communication.SerialCommunicator import ControlModes


class SteeringTransient:
    STEP_DIST = 0.01
    MAX_TRANS_DIST = 0.15
    CITY_SPEED = 25

    def __init__(self, obstacler=None):
        self.__control_base = ControlBase()
        self.__obstacler = obstacler

        self.__step_delay = None
        self.__steerings = []

    def performTransient(self, init_steering, final_steering, speed=CITY_SPEED, trans_dist=MAX_TRANS_DIST):
        self.__control_base.nucleo.setControlMode(ControlModes.LINEAR)
        self.__computeTransient(init_steering, final_steering, speed, trans_dist)
        self.__control_base.logger.debug('Performing steering transient')
        for steering in self.__steerings:
            sleep(self.__step_delay)
            self.__tickForStateChange()
            self.__control_base.nucleo.sendCommand(steering)
            if self.__obstacler is not None:
                self.__obstacler.blockForObstacle()

    def __computeTransient(self, init_steer, final_steer, speed, trans_dist):
        self.__steerings = []
        steer_diff = final_steer - init_steer
        rel_duration = (abs(steer_diff) / 100)
        steps_amt = max(1, round((trans_dist / self.STEP_DIST) * rel_duration))
        self.__step_delay = (trans_dist * rel_duration * 100) / (speed * steps_amt)
        for i in range(steps_amt + 1):
            steer_value = init_steer + steer_diff * (i / steps_amt)
            self.__steerings.append(round(steer_value))

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()