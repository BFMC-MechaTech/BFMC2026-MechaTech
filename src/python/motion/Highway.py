from auxiliary.ControlBase import ControlBase
from motion.tickers.LaneFollowing import LaneHandler
from motion.tickers.ObstacleHandling import ObstacleHandler
from motion.tickers.overtake.Overtaking import OvertakeHandler
from motion.auxiliary.SpeedTransition import SpeedTransient
from motion.auxiliary.SteeringTransition import SteeringTransient


class HighwayHandler:
    HIGHWAY_SPEED = 35
    CITY_SPEED = 25

    OVERTAKE_SAFE_DIST = 5.75
    OVERTAKE_RETURN_SAFE_DIST = 5.1
    HIGHWAY_MIN_DIST = 6.2
    ENTER_MIN_DIST = 0.55
    LANE_SWITCH_DIST = 0.45
    EXIT_STEER = -75
    CONVERGENCE_WAIT = 0.2
    UPD_PER = 0.025

    def __init__(self):
        self.__control_base = ControlBase()
        self.__obstacler = ObstacleHandler()
        self.__follower = LaneHandler()
        self.__overtaker = OvertakeHandler(self.__obstacler,
                                           self.OVERTAKE_SAFE_DIST,
                                           self.OVERTAKE_RETURN_SAFE_DIST)
        self.__transient = SteeringTransient(self.__obstacler)
        self.__exit_sign = False

    def passHighway(self):
        self.__executeEntryStage()
        self.__blockForHighwayExit()
        self.__executeExitStage()

    def __executeEntryStage(self):
        self.__control_base.logger.info('Entering...')
        self.__control_base.corrector.correctAtHighway()
        detect_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForExit()
            self.__follower.tickForLane('right', thick_lines=True)
            self.__obstacler.tickForObstacle()
            passed_dist = self.__control_base.machine.getDistance() - detect_dist
            if (self.__control_base.lane_tracker.getLaneProperties() == ['Dashed', 'Continuous']
                ) and passed_dist >= self.ENTER_MIN_DIST:
                SpeedTransient(final_speed=self.HIGHWAY_SPEED)
                return

    def __blockForHighwayExit(self):
        self.__control_base.corrector.enableCorrection()
        enter_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForExit()
            self.__follower.tickForLane(thick_lines=True)
            self.__obstacler.tickForObstacle(self.HIGHWAY_SPEED)
            sign = self.__control_base.object_detector.getSign()
            convergence = self.__control_base.lane_tracker.getHighwayExitStatus()
            passed_dist = self.__control_base.machine.getDistance() - enter_dist
            if passed_dist >= self.HIGHWAY_MIN_DIST and (convergence or sign == 'Highway_exit'):
                if convergence and not self.__overtaker.isInterruptedOvertake():
                    self.__control_base.logger.info('Road convergence detected')
                    self.__control_base.logger.info('Exiting...')
                else:
                    self.__control_base.logger.info(f'Sign detected: {sign}')
                    self.__exit_sign = True
                SpeedTransient(init_speed=self.HIGHWAY_SPEED)
                return
            else:
                self.__overtaker.blockForOvertake(self.HIGHWAY_SPEED)

    def __executeExitStage(self):
        if not self.__exit_sign:
            self.__control_base.corrector.correctAtHighway(False)
            detect_dist = self.__control_base.machine.getDistance()
            last_steering = self.__follower.getLastSteering()
            self.__transient.performTransient(last_steering, self.EXIT_STEER)
            while True:
                self.__tickForExit()
                self.__obstacler.tickForObstacle()
                passed_dist = self.__control_base.machine.getDistance() - detect_dist
                if passed_dist >= self.LANE_SWITCH_DIST:
                    self.__follower.restartFollowing(None)
                    break
        self.__control_base.corrector.enableCorrection()

    def __tickForExit(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()

    def __del__(self):
        del self.__obstacler
        del self.__follower
        del self.__overtaker
        del self.__transient