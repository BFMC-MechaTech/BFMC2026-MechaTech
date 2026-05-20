from time import sleep
from enum import Enum

from auxiliary.ControlBase import ControlBase
from motion.auxiliary.SteeringTransition import SteeringTransient
from motion.auxiliary.SpeedReset import SpeedResetByDistance
from motion.tickers.AngleAligning import Aligner
from motion.tickers.ObstacleHandling import ObstacleHandler


class Turns(Enum):
    LEFT_TURN = 0
    RIGHT_TURN = 1
    FORWARD = 2


class Intersection:
    UPD_PER = 0.025
    HEADING_BACKLASH = 10

    LEFT_TURN_ALN_DIST = 0.51
    LEFT_TURN_STEER = -85
    RIGHT_TURN_ALN_DIST = 0.135
    RIGHT_TURN_STEER = 95
    RIGHT_TURN_CENTER_OFFSET = 25
    PASSTHROUGH_ALN_DIST = 1.35
    PASSTHROUGH_DIST = 1.5

    MIN_STAGE1_DIST = 0.20

    INTERSECTION_SPEED = 30
    CROSSWALK_SPEED = 20
    CROSSWALK_PASS_DIST = 0.47

    FICTIVE_CROSSWALK_DIST = 0.27
    FICTIVE_STOP_LINE_ID = 26

    EXTREME_STOP_LINE_ID = 4
    EXTREME_ADDON_DIST = 0.105

    def __init__(self):
        self.__control_base = ControlBase()
        self.__obstacler = ObstacleHandler()
        self.__aligner = Aligner()
        self.__transient = SteeringTransient(self.__obstacler)

        self.__post_crosswalk = False
        self.__turn_start_dist = None

    def passIntersection(self, turn: Turns = Turns.FORWARD, pre_crosswalk=False, id=None):
        turn_actions = {
            Turns.FORWARD: ("Forward", self.PASSTHROUGH_ALN_DIST, None),
            Turns.LEFT_TURN: ("Left turn", self.LEFT_TURN_ALN_DIST, self.LEFT_TURN_STEER),
            Turns.RIGHT_TURN: ("Right turn", self.RIGHT_TURN_ALN_DIST, self.RIGHT_TURN_STEER),
        }

        if turn in turn_actions:
            self.__control_base.corrector.disableCorrection()
            if pre_crosswalk:
                SpeedResetByDistance(self.CROSSWALK_PASS_DIST,
                                     set_speed=self.CROSSWALK_SPEED,
                                     reset_speed=self.INTERSECTION_SPEED)
            else:
                self.__control_base.nucleo.setSpeedSetpoint(self.INTERSECTION_SPEED)
            log_msg, aln_dist, steer = turn_actions[turn]
            total_aln_dist = aln_dist + (self.CROSSWALK_PASS_DIST if pre_crosswalk else 0) + (
                self.FICTIVE_CROSSWALK_DIST if (
                    id is not None and id == self.FICTIVE_STOP_LINE_ID and turn == Turns.FORWARD) else 0) + (
                        self.EXTREME_ADDON_DIST if (
                            id is not None and id == self.EXTREME_STOP_LINE_ID and turn == Turns.RIGHT_TURN) else 0
                    )
            self.__executeAlignStage(total_aln_dist)
            self.__control_base.logger.info(log_msg)
            if steer is not None:
                self.__executeTurn(steer)
            self.__control_base.corrector.enableCorrection()

    def __executeTurn(self, steer):
        self.__executeTransient(steer)
        self.__executeTurnStage1(steer)
        self.__executeTurnStage2(steer)

    def __executeAlignStage(self, thres_dist):
        if thres_dist:
            self.__aligner.restartAligning(keep_speed=True)
            while True:
                sleep(self.UPD_PER)
                self.__tickForStateChange()
                self.__aligner.tickForAlign()
                self.__obstacler.tickForObstacle()
                curr_dist = self.__aligner.getPassedDistance()
                if curr_dist > thres_dist:
                    self.__control_base.logger.debug('Aligning stage finished')
                    return
        self.__control_base.nucleo.setSpeedSetpoint(self.INTERSECTION_SPEED)

    def __executeTransient(self, final_steering):
        self.__turn_start_dist = self.__control_base.machine.getDistance()
        last_steering = self.__aligner.getLastSteering()
        self.__transient.performTransient(last_steering, final_steering)

    def __executeTurnStage1(self, turn_steering):
        self.__control_base.nucleo.sendCommand(turn_steering)
        prev_dir = self.__control_base.machine.getDirection()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            passed_dist = self.__control_base.machine.getDistance() - self.__turn_start_dist
            curr_dir = self.__control_base.machine.getDirection()
            self.__control_base.augmentator.trigChevrons(passed_dist, turn_steering)
            if prev_dir != curr_dir and passed_dist > self.MIN_STAGE1_DIST:
                self.__control_base.logger.debug('Turn stage 1 finished')
                return

    def __executeTurnStage2(self, turn_steering):
        while True:
            self.__tickForStateChange()
            self.__tickForCrosswalk()
            self.__obstacler.tickForObstacle()
            passed_dist = self.__control_base.machine.getDistance() - self.__turn_start_dist
            self.__control_base.augmentator.trigChevrons(passed_dist, turn_steering)
            if abs(self.__control_base.machine.getRelativeHeading()) < self.HEADING_BACKLASH:
                self.__control_base.logger.debug('Turn stage 2 finished')
                return

    def __tickForCrosswalk(self):
        if self.__post_crosswalk:
            return
        lane_frame = self.__control_base.camera.generateLaneFrame()
        self.__control_base.lane_tracker.computeRawSteering(lane_frame)
        sign = self.__control_base.object_detector.getSign()
        crosswalk = self.__control_base.lane_tracker.getCrosswalkStatus()
        if sign == 'Crosswalk' or crosswalk:
            SpeedResetByDistance(self.CROSSWALK_PASS_DIST, self.CROSSWALK_SPEED)
            self.__post_crosswalk = True

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__del__()
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()

    def __del__(self):
        del self.__obstacler
        del self.__transient
        del self.__aligner