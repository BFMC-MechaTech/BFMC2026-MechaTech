from time import sleep
import numpy as np
from threading import Thread
from auxiliary.ControlBase import ControlBase


class SpeedTransient:
    STEP_DELAY = 0.1
    TRANS_PER = 1.35
    CITY_SPEED = 25

    STEPS_AMT = round(TRANS_PER / STEP_DELAY)

    def __init__(self, final_speed=CITY_SPEED, init_speed=CITY_SPEED):
        self.__init_speed = init_speed
        self.__final_speed = final_speed
        self.__control_base = ControlBase()
        self.__control_base.logger.info('Accelerating' if final_speed > init_speed else 'Decelerating')
        Thread(target=self.__performTransient, daemon=True).start()

    def __performTransient(self):
        speeds = np.linspace(self.__init_speed, self.__final_speed, self.STEPS_AMT)
        rounded_speeds = np.round(speeds).astype(int)
        prev_speed = None
        for speed in rounded_speeds:
            prev_speed = speed
            self.__control_base.nucleo.setSpeedSetpoint(speed)
            sleep(self.STEP_DELAY)
            if prev_speed != self.__control_base.nucleo.getSpeedSetpoint():
                return