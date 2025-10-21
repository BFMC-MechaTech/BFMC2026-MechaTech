from time import sleep

from auxiliary.ControlBase import ControlBase
from decisive.Navigator import Navigator
from motion.Intersection import Intersection
from motion.Intersection import Turns
from motion.Parking import ParkingMaster
from motion.Roundabout import Roundabout
from motion.Highway import HighwayHandler
from motion.tickers.overtake.Overtaking import OvertakeHandler
from motion.tickers.AngleAligning import Aligner
from motion.tickers.LaneFollowing import LaneHandler
from motion.tickers.ObstacleHandling import ObstacleHandler
from motion.auxiliary.SpeedTransition import SpeedTransient
from motion.auxiliary.SpeedReset import SpeedResetByDistance


class Operator:
    UPD_PER = 0.025
    CITY_SPEED = 25
    PARKING_ZONE_SPEED = 18
    INTERS_BACKW_SPEED = -8
    STOP_RECOVERY_SPEED = 20

    CROSSWALK_SPEED = 20
    CROSSWALK_DIST = 0.52
    CHESSBOARD_DIST = 0.65

    STOP_LINE_REL_DIST = 25
    STOP_SIGN_PAUSE = 2.5

    def __init__(self):
        self.__control_base = ControlBase()
        self.__navigator = Navigator()
        self.__aligner = Aligner()
        self.__follower = LaneHandler()
        self.__obstacler = ObstacleHandler()
        self.__overtaker = OvertakeHandler(self.__obstacler)

        self.__stop_line = False
        self.__new_stop_line = True
        self.__first_detection = True
        self.__passive_road = False
        self.__last_inference_dist = 0

        self.__parking_zone_passed = False
        self.__parking_succeeded = False

    def startOperation(self, starting_point=False):
        self.__control_base.object_detector.startDetection()
        self.__control_base.nucleo.restartNVIC()
        self.__control_base.nucleo.startReceiving()
        self.__control_base.machine.startStateMachine()
        self.__control_base.corrector.startCorrection()
        if starting_point:
            self.__handleLightStart()
            self.__passChessboard()
        self.__follower.restartFollowing()

    def tickForOperation(self):
        self.__follower.tickForLane(opt_block=self.__stop_line)
        self.__obstacler.tickForObstacle()
        self.__stop_line = self.__follower.tickForStopLine()
        curr_speed = self.__control_base.nucleo.getSpeedSetpoint()
        curr_dist = self.__control_base.machine.getDistance()

        if 'Dashed' in self.__control_base.lane_tracker.getLaneProperties():
            self.__obstacler.processTunnelState()

        if self.__stop_line and self.__new_stop_line:
            if self.__first_detection:
                self.__control_base.object_detector.switchDetectionMode()
                self.__first_detection = False
            stop_line_level = self.__control_base.stop_detector.getStopLineLevel()

            if stop_line_level <= self.STOP_LINE_REL_DIST:
                self.__new_stop_line = False
                turn, self.__passive_road = self.__navigator.getNextTurn()

                if not self.__verifyMandatoryCrosswalk(turn):
                    self.__navigator.restorePrevStep()
                    turn, self.__passive_road = self.__navigator.getNextTurn()

                slope = self.__control_base.stop_detector.getStopLineSlope()
                self.__control_base.machine.injectRelativeHeading(slope)
                self.__last_inference_dist = curr_dist
                self.__analyzeIntersectionAndAct(turn)

        elif not self.__stop_line and not self.__new_stop_line and (
            curr_dist - self.__last_inference_dist > self.CROSSWALK_DIST) and (
                curr_speed != self.CROSSWALK_SPEED):
            self.__new_stop_line = True
            self.__first_detection = True

        elif not self.__stop_line and not self.__passive_road:
            self.__overtaker.blockForOvertake()
            sign = str(self.__control_base.object_detector.getSign())
            if sign != 'None':
                self.__analyzeStraySignAndAct(sign)

    def __verifyMandatoryCrosswalk(self, turn):
        if turn == Turns.CROSSWALK:
            sign = str(self.__control_base.object_detector.getSign())
            crosswalk = self.__control_base.lane_tracker.getCrosswalkStatus()
            if not (sign == 'Crosswalk' or (crosswalk and sign == 'None')):
                return False
        return True

    def __analyzeIntersectionAndAct(self, turn):
        sign = str(self.__control_base.object_detector.getSign())
        crosswalk = self.__control_base.lane_tracker.getCrosswalkStatus()
        self.__control_base.logger.info(f'Sign detected: {sign}')
        self.__flushDetections()

        if sign == 'Crosswalk' or (crosswalk and sign == 'None'):
            if turn is None:
                SpeedResetByDistance(self.CROSSWALK_DIST, self.CROSSWALK_SPEED)
                return
            Intersection().passIntersection(turn, True)
            self.__follower.restartFollowing()
            return

        if sign == 'Round-about':
            Roundabout().passRoundabout(self.__navigator.turnToExit(turn))
            self.__follower.restartFollowing()
            return

        if sign == 'Stop':
            self.__control_base.nucleo.setSpeedSetpoint(0)
            self.__control_base.nucleo.sendCommand()
            sleep(self.STOP_SIGN_PAUSE)
            self.__control_base.nucleo.setSpeedSetpoint(self.CITY_SPEED)
        elif sign == 'Light':
            color = self.__control_base.object_detector.getLightColor()
            self.__control_base.logger.info(f'Color: {color}')
            if color != 'Green':
                self.__blockForGreen(color)
                self.__recoverStopPosition()

        if not self.__passive_road:
            Intersection().passIntersection(turn)
            self.__follower.restartFollowing(None)

    def __analyzeStraySignAndAct(self, sign):
        if sign == 'Parking' and not self.__parking_zone_passed:
            self.__control_base.logger.info(f'Sign detected: {sign}')
            if self.__parking_succeeded:
                SpeedTransient(init_speed=self.PARKING_ZONE_SPEED)
                self.__parking_zone_passed = True
                return
            parker = ParkingMaster()
            while not self.__control_base.is_stop_signal():
                if parker.tickForSpot() and parker.executeManeuver():
                    self.__parking_succeeded = True
                    return
        elif sign == 'Highway_entrance':
            self.__control_base.logger.info(f'Sign detected: {sign}')
            HighwayHandler().passHighway()

    def __blockForGreen(self, color):
        self.__aligner.restartAligning(self.INTERS_BACKW_SPEED)
        while color != 'Green':
            self.__tickForExit()
            self.__follower.tickForStopLine()
            sign = self.__control_base.object_detector.getSign()
            color = self.__control_base.object_detector.getLightColor()
            self.__processTrafficLight(sign)
        self.__control_base.logger.info(f'Color: {color}')

    def __processTrafficLight(self, sign):
        speed = self.__control_base.nucleo.getReadings('measured speed')
        if sign == 'Light':
            if speed != 0:
                self.__control_base.nucleo.setSpeedSetpoint(0)
                self.__control_base.nucleo.sendCommand()
            return
        elif speed != self.INTERS_BACKW_SPEED:
            self.__control_base.nucleo.setSpeedSetpoint(self.INTERS_BACKW_SPEED)
        self.__aligner.tickForAlign()

    def __recoverStopPosition(self):
        stop_line_level = self.__control_base.stop_detector.getStopLineLevel()
        if stop_line_level is not None and stop_line_level > self.STOP_LINE_REL_DIST:
            self.__follower.restartFollowing(self.STOP_RECOVERY_SPEED)
            while stop_line_level < self.STOP_LINE_REL_DIST:
                self.__tickForExit()
                self.__follower.tickForLane(opt_block=True)
                self.__follower.tickForStopLine()
                stop_line_level = self.__control_base.stop_detector.getStopLineLevel()

    def __handleLightStart(self):
        light_detected = False
        while True:
            sleep(self.UPD_PER)
            self.__tickForExit()
            sign = self.__control_base.object_detector.getSign()
            color = self.__control_base.object_detector.getLightColor()
            if sign == 'Light' and not light_detected:
                self.__control_base.logger.info('Waiting for green light...')
                light_detected = True
            elif light_detected and sign != 'Light':
                self.__control_base.logger.warn('Traffic light lost')
                light_detected = False
            elif color == 'Green':
                self.__control_base.logger.info('Start')
                return

    def __passChessboard(self):
        self.__aligner.restartAligning()
        while True:
            sleep(self.UPD_PER)
            self.__tickForExit()
            self.__aligner.tickForAlign()
            self.__obstacler.tickForObstacle()
            curr_dist = self.__aligner.getPassedDistance()
            if curr_dist > self.CHESSBOARD_DIST:
                return

    def __flushDetections(self):
        self.__control_base.object_detector.switchDetectionMode()
        self.__control_base.lane_tracker.resetLines()
        self.__control_base.stop_detector.resetStopLine()

    def __tickForExit(self):
        if self.__control_base.is_stop_signal():
            self.__control_base.call_exit_handler()