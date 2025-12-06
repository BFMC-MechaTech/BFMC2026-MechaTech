from threading import Thread
from time import sleep

from auxiliary.ControlBase import ControlBase


class SpeedResetByDistance:
    CITY_SPEED = 25
    UPD_PER = 0.05

    def __init__(self, reset_distance, set_speed=CITY_SPEED, reset_speed=CITY_SPEED):
        self.__control_base = ControlBase()
        self.__reset_distance = reset_distance
        self.__reset_speed = reset_speed

        self.__start_dist = self.__control_base.machine.getDistance()
        self.__control_base.optimizer.disableSpeedOptimization()
        self.__control_base.nucleo.setSpeedSetpoint(set_speed)
        Thread(target=self.__tickReset, daemon=True).start()

    def __tickReset(self):
        while True:
            sleep(self.UPD_PER)
            curr_dist = self.__control_base.machine.getDistance()
            if curr_dist - self.__start_dist >= self.__reset_distance:
                self.__control_base.nucleo.setSpeedSetpoint(self.__reset_speed)
                self.__control_base.optimizer.enableSpeedOptimization()
                return