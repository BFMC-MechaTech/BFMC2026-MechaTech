from auxiliary.ControlBase import ControlBase
from motion.tickers.LaneFollowing import LaneHandler
from motion.tickers.ObstacleHandling import ObstacleHandler
from motion.tickers.Overtaking import OvertakeHandler
from motion.auxiliary.SteeringTransition import SteeringTransient


class HighwayHandler:
    HIGHWAY_SPEED = 50
    CITY_SPEED = 25

    OVERTAKE_RETURN_SAFE_DIST = 7.25  # 6.85 if 40
    HIGHWAY_MIN_DIST = 6.45  # 6.65 if 40
    HIGHWAY_MAX_DIST = 8.05
    ENTER_MIN_DIST = 0.95
    POST_ENTER_LEAN = -20
    POST_EXIT_LEAN = 20
    POST_ENTER_TRACKING_DIST = 0.5
    POST_EXIT_TRACKING_DIST = 0.35
    EXIT_SWITCH_DIST = 0.6
    EXIT_STEER = -78
    CONVERGENCE_WAIT_DIST = 0.2
    UPD_PER = 0.025

    def __init__(self):
        self.__control_base = ControlBase()
        self.__obstacler = ObstacleHandler()
        self.__follower = LaneHandler()
        self.__overtaker = OvertakeHandler(self.__obstacler, self.OVERTAKE_RETURN_SAFE_DIST)
        self.__transient = SteeringTransient(self.__obstacler)

    def passHighway(self):
        self.__executeEntryStage()
        self.__postEnterTracking()
        self.__blockForHighwayExit()
        self.__executeExitStage()
        self.__postExitTracking()

    def __executeEntryStage(self):
        self.__control_base.logger.info('Entering...')
        self.__control_base.corrector.correctAtHighway()
        self.__control_base.optimizer.disableSpeedOptimization()
        detect_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__follower.tickForLane('right', opt_block=True, thick_lines=True)
            self.__obstacler.tickForObstacle()
            passed_dist = self.__control_base.machine.getDistance() - detect_dist
            if (self.__control_base.lane_tracker.getLaneProperties() == ['Dashed', 'Continuous']
                ) and passed_dist >= self.ENTER_MIN_DIST:
                self.__control_base.nucleo.setSpeedSetpoint(self.HIGHWAY_SPEED)
                self.__control_base.object_detector.switchDetectionMode()
                return

    def __blockForHighwayExit(self):
        self.__control_base.corrector.enableCorrection()
        enter_dist = self.__control_base.machine.getDistance()
        detect_dist = None
        exit_sign = False
        while True:
            self.__tickForStateChange()
            self.__follower.tickForLane(thick_lines=True)
            self.__obstacler.tickForObstacle(self.HIGHWAY_SPEED, simple=True)
            sign = self.__control_base.object_detector.getSign()
            convergence = self.__control_base.lane_tracker.getHighwayExitStatus()
            passed_dist = self.__control_base.machine.getDistance() - enter_dist
            if passed_dist >= self.HIGHWAY_MIN_DIST:
                if self.__control_base.object_detector.isFastMode():
                    self.__control_base.object_detector.switchDetectionMode()
                if not exit_sign and sign == 'Highway_exit':
                    self.__control_base.logger.info(f'Sign detected: {sign}')
                    detect_dist = passed_dist
                    exit_sign = True
                if convergence or passed_dist >= self.HIGHWAY_MAX_DIST or (
                    exit_sign and passed_dist - detect_dist >= self.CONVERGENCE_WAIT_DIST):
                    if convergence and not self.__overtaker.isInterruptedOvertake():
                        self.__control_base.logger.info('Road convergence detected')
                    self.__control_base.logger.info('Exiting...')
                    self.__control_base.nucleo.setSpeedSetpoint(self.CITY_SPEED)
                    return
            self.__overtaker.blockForOvertake(self.HIGHWAY_SPEED)

    def __executeExitStage(self):
        if not self.__overtaker.isInterruptedOvertake():
            self.__control_base.corrector.correctAtHighway(False)
            detect_dist = self.__control_base.machine.getDistance()
            last_steering = self.__follower.getLastSteering()
            self.__transient.performTransient(last_steering, self.EXIT_STEER)
            while True:
                self.__tickForStateChange()
                self.__obstacler.tickForObstacle()
                passed_dist = self.__control_base.machine.getDistance() - detect_dist
                if passed_dist >= self.EXIT_SWITCH_DIST:
                    self.__follower.restartFollowing(None)
                    break
        self.__control_base.corrector.enableCorrection()
        self.__control_base.optimizer.enableSpeedOptimization()

    def __postEnterTracking(self):
        init_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle(self.HIGHWAY_SPEED, simple=True)
            self.__follower.tickForLane('right', lean=self.POST_ENTER_LEAN,
                                        opt_block=True, thick_lines=True)
            passed_dist = self.__control_base.machine.getDistance() - init_dist
            if passed_dist >= self.POST_ENTER_TRACKING_DIST:
                return

    def __postExitTracking(self):
        init_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            self.__follower.tickForLane(lean=self.POST_EXIT_LEAN, thick_lines=True)
            passed_dist = self.__control_base.machine.getDistance() - init_dist
            if passed_dist >= self.POST_EXIT_TRACKING_DIST:
                self.__follower.restartFollowing(None, self.POST_EXIT_LEAN)
                return

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()

    def __del__(self):
        del self.__obstacler
        del self.__follower
        del self.__overtaker
        del self.__transient