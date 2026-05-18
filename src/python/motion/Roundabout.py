from time import sleep
from enum import Enum

from auxiliary.ControlBase import ControlBase
from motion.auxiliary.SteeringTransition import SteeringTransient
from motion.tickers.AngleAligning import Aligner
from motion.tickers.LaneFollowing import LaneHandler
from motion.tickers.ObstacleHandling import ObstacleHandler


class Exits(Enum):
    RIGHT_EXIT = 1
    FORWARD_EXIT = 2
    LEFT_EXIT = 3
    TURNAROUND = 4


class Roundabout:
    UPD_PER = 0.025
    CITY_SPEED = 25

    INIT_ALN_DIST = 0.32
    ENTER_DIST = 0.39
    EXIT_DIST = 0.60

    ENTER_STEER = 80
    BIAS_STEER = -97
    EXIT_LEAN_STEER = 5
    EXIT_CENTER_OFFSET = 15

    def __init__(self):
        self.__control_base = ControlBase()
        self.__obstacler = ObstacleHandler()
        self.__aligner = Aligner()
        self.__follower = LaneHandler()
        self.__transient = SteeringTransient(self.__obstacler)

    def passRoundabout(self, exit: Exits):
        self.__control_base.optimizer.disableSpeedOptimization()
        self.__control_base.nucleo.setSpeedSetpoint(self.CITY_SPEED)
        self.__executeAlignStage(self.INIT_ALN_DIST)
        self.__executeEnteringStage()
        self.__blockForMathingExit(exit)
        self.__executeExitingStage()
        self.__control_base.optimizer.enableSpeedOptimization()

    def __executeAlignStage(self, thres_dist):
        self.__aligner.restartAligning()
        while True:
            sleep(self.UPD_PER)
            self.__tickForStateChange()
            self.__aligner.tickForAlign()
            self.__obstacler.tickForObstacle()
            curr_dist = self.__aligner.getPassedDistance()
            if curr_dist > thres_dist:
                self.__control_base.logger.debug('Aligning stage finished')
                return

    def __executeEnteringStage(self):
        self.__control_base.logger.info('Entering...')
        last_steering = self.__aligner.getLastSteering()
        self.__transient.performTransient(last_steering, self.ENTER_STEER)
        self.__fixedSteeringWait(self.ENTER_DIST, self.ENTER_STEER)
        self.__control_base.logger.debug('Entering stage finished')

    def __blockForMathingExit(self, exit: Exits):
        self.__follower.restartFollowing()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            self.__follower.tickForLane('left', self.BIAS_STEER,
                                        opt_block=True, exits_counting=True)
            curr_exit = self.__control_base.exits_tracker.getExitsCount()
            if curr_exit == exit.value:
                self.__control_base.exits_tracker.reset()
                return

    def __fixedSteeringWait(self, thres_dist, steering):
        detect_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            passed_dist = self.__control_base.machine.getDistance() - detect_dist
            self.__control_base.augmentator.trigChevrons(passed_dist, steering)
            if passed_dist >= thres_dist:
                return

    def __executeExitingStage(self):
        self.__control_base.logger.info('Exiting...')
        detect_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            self.__follower.tickForLane('right', -self.BIAS_STEER,
                                        -self.EXIT_LEAN_STEER, opt_block=True)
            passed_dist = self.__control_base.machine.getDistance() - detect_dist
            if passed_dist >= self.EXIT_DIST:
                self.__control_base.logger.debug('Exiting stage finished')
                return

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()

    def __del__(self):
        del self.__obstacler
        del self.__aligner
        del self.__follower
        del self.__transient