from time import sleep
from collections import Counter

from auxiliary.ControlBase import ControlBase
from localization.Localization import Localizer
from decisive.Navigation import Navigator
from motion.Intersection import Intersection, Turns
from motion.Parking import ParkingMaster
from motion.Roundabout import Roundabout
from motion.Highway import HighwayHandler
from motion.tickers.Overtaking import OvertakeHandler
from motion.tickers.AngleAligning import Aligner
from motion.tickers.LaneFollowing import LaneHandler
from motion.tickers.ObstacleHandling import ObstacleHandler
from motion.auxiliary.SpeedReset import SpeedResetByDistance
from motion.auxiliary.SteeringTransition import SteeringTransient


class Operator:
    UPD_PER = 0.025
    CITY_SPEED = 25
    INTERS_BACKW_SPEED = -8
    STOP_RECOVERY_SPEED = 20

    CROSSWALK_SPEED = 20
    CROSSWALK_DIST = 0.52
    CHESSBOARD_DIST = 0.65
    SHORT_LEFT_TURN_DIST = 0.55

    STOP_LINE_REL_DIST = 25
    STOP_SIGN_PAUSE = 2

    HIGHWAY_ENTER_SPOTS = ((14.70, 10.77), (5.89, 11.78))
    PARKING_SPOTS = ((8.54, 0.90), (12.33, 0.92))
    FOG_SPOT = [(0.77, 0.56)]
    DIVERGENCE_SPOT = [(6.65, 0.86)]
    VALIDATION_RADIUS = 1.0
    DEVERGENCE_RADIUS = 0.5
    FOG_RADIUS = 1.75

    MISS_SPOTS = ([(19.6, 12.9)], [(19.78, 10.93)])
    MISS_SPOT_RADIUS = 0.35
    MISS_SPOT_HEADING_RANGE = (110, 120)
    MISS_SPOT_END_STEERING = 77
    MISS_SPOT_PASS_DIST = 0.72

    PRESCRIBED_STOPS = (26, 24)

    def __init__(self):
        self.__control_base = ControlBase()
        self.__navigator = Navigator()
        self.__aligner = Aligner()
        self.__follower = LaneHandler()
        self.__obstacler = ObstacleHandler()
        self.__transient = SteeringTransient(self.__obstacler)
        self.__overtaker = OvertakeHandler(self.__obstacler)

        self.__stop_line = False
        self.__new_stop_line = True
        self.__first_detection = True
        self.__last_inference_dist = 0

        self.__parking_zone_passed = False
        self.__parking_succeeded = False

        self.__adherence = 'best'

    def startOperation(self, localize, starting_point=False):
        self.__control_base.object_detector.startDetection()
        self.__control_base.nucleo.restartNVIC()
        self.__control_base.nucleo.startReceiving()
        if localize:
            path = Localizer().composePath()
            if path is None:
                self.__control_base.logger.error('Failed to localize, starting with predefined path')
                self.__navigator.predefinePath()
            else:
                self.__navigator.setPath(path)
        else:
            self.__navigator.predefinePath()
        self.__control_base.machine.startStateMachine()
        self.__control_base.corrector.startCorrection()
        if not localize and starting_point:
            self.__handleLightStart()
            self.__passChessboard()
        self.__follower.restartFollowing()

    def tickForOperation(self):
        self.__tickForStateChange()
        self.__follower.tickForLane(adherence=self.__adherence, opt_block=self.__stop_line)
        self.__stop_line = self.__follower.tickForStopLine()
        curr_speed = self.__control_base.nucleo.getSpeedSetpoint()
        curr_dist = self.__control_base.machine.getDistance()

        if self.__stop_line and self.__new_stop_line:
            if self.__first_detection:
                self.__control_base.object_detector.switchDetectionMode()
                self.__control_base.setOvertakeProcess(False)
                self.__first_detection = False
            stop_line_level = self.__control_base.stop_detector.getStopLineLevel()

            if stop_line_level <= self.STOP_LINE_REL_DIST:
                self.__new_stop_line = False
                slope = self.__control_base.stop_detector.getStopLineSlope()

                self.__control_base.machine.injectRelativeHeading(slope)
                self.__last_inference_dist = curr_dist
                self.__analyzeIntersectionAndAct()

        elif not self.__stop_line and not self.__new_stop_line and (
            curr_dist - self.__last_inference_dist > self.CROSSWALK_DIST) and (
                curr_speed != self.CROSSWALK_SPEED):
            self.__new_stop_line = True
            self.__first_detection = True

        elif not self.__stop_line:
            x, y = self.__control_base.machine.getPosition()
            ignore_tof = self.__inZone(x, y, self.FOG_SPOT, self.FOG_RADIUS)
            self.__obstacler.tickForObstacle(ignore_tof=ignore_tof)
            self.__overtaker.blockForOvertake()
            self.__obstacler.processTunnelState()
            self.__blockForMissingMarkingsSpot(x, y)
            self.__tickForDivergent(x, y)
            self.__tickForPreventiveLaneReset()
            sign = str(self.__control_base.object_detector.getSign())
            if sign != 'None':
                self.__analyzeStraySignAndAct(sign, x, y)

    def __analyzeIntersectionAndAct(self):
        turn, passive_junction_pass, stop_line_id = self.__navigator.getNextTurn()
        sign = str(self.__control_base.object_detector.getSign())
        crosswalk = self.__control_base.lane_tracker.getCrosswalkStatus()
        self.__control_base.logger.info(f'Sign detected: {sign}')
        self.__flushDetections()

        if sign == 'Crosswalk' or (crosswalk and (sign == 'None' or sign == 'One-way')):
            if turn is None:
                SpeedResetByDistance(self.CROSSWALK_DIST, self.CROSSWALK_SPEED)
                return
            Intersection().passIntersection(turn, True)
            offset = Intersection.RIGHT_TURN_CENTER_OFFSET if turn == Turns.RIGHT_TURN else 0
            self.__follower.restartFollowing(center_offset=offset)
            return

        if sign == 'Round-about':
            Roundabout().passRoundabout(self.__navigator.turnToExit(turn))
            self.__follower.restartFollowing(center_offset=Roundabout.EXIT_CENTER_OFFSET)
            return

        if sign == 'Stop' or stop_line_id in self.PRESCRIBED_STOPS:
            self.__control_base.nucleo.setSpeedSetpoint(0)
            self.__control_base.nucleo.sendCommand()
            sleep(self.STOP_SIGN_PAUSE)
            self.__control_base.nucleo.setSpeedSetpoint(self.CITY_SPEED)
        elif sign == 'Light':
            color = self.__predictLightColor()
            self.__control_base.logger.info(f'Color: {color}')
            if color != 'Green':
                self.__blockForGreen(color)
                self.__recoverStopPosition()

        if not passive_junction_pass:
            if stop_line_id == 3 and turn == Turns.LEFT_TURN:
                self.__passShortLeftTurn()
                return
            else:
                Intersection().passIntersection(turn, id=stop_line_id)
                offset = Intersection.RIGHT_TURN_CENTER_OFFSET if turn == Turns.RIGHT_TURN else 0
                self.__follower.restartFollowing(None, offset)
                return
        self.__control_base.corrector.disableForDistance(Intersection.PASSTHROUGH_DIST)
        self.__control_base.nucleo.setSpeedSetpoint(self.__control_base.optimizer.MAX_SPEED)

    def __analyzeStraySignAndAct(self, sign, x, y):
        if sign == 'Parking' and not self.__parking_zone_passed and (
            self.__inZone(x, y, self.PARKING_SPOTS, self.VALIDATION_RADIUS)):
            self.__control_base.logger.info(f'Sign detected: {sign}')
            if self.__parking_succeeded:
                self.__control_base.optimizer.enableSpeedOptimization()
                self.__control_base.setParkingZone(False)
                self.__parking_zone_passed = True
                return
            self.__control_base.optimizer.disableSpeedOptimization()
            self.__control_base.setParkingZone(True)
            parker = ParkingMaster()
            while True:
                if parker.tickForSpot() and parker.executeManeuver():
                    self.__parking_succeeded = True
                    return
        elif sign == 'Highway_entrance' and (
            self.__inZone(x, y, self.HIGHWAY_ENTER_SPOTS, self.VALIDATION_RADIUS)):
            self.__control_base.logger.info(f'Sign detected: {sign}')
            HighwayHandler().passHighway()

    def __predictLightColor(self):
        x, y = self.__control_base.machine.getPosition()
        cam_color = self.__control_base.object_detector.getLightColor()
        server_colors = self.__control_base.semaphore_tracker.getLightColor(x, y)
        all_readings = [color for color in [cam_color, *server_colors] if color is not None]
        if all_readings:
            mode_color, count = Counter(all_readings).most_common(1)[0]
            if count > 1:
                return mode_color
        if len(set(all_readings)) == 3 or any(col is None for col in server_colors):
            return cam_color
        if cam_color is None:
            return server_colors[1] if server_colors else None
        return None

    def __blockForGreen(self, color):
        self.__control_base.optimizer.disableSpeedOptimization()
        self.__aligner.restartAligning(self.INTERS_BACKW_SPEED)
        while color != 'Green':
            self.__tickForStateChange()
            self.__follower.tickForStopLine()
            sign = self.__control_base.object_detector.getSign()
            color = self.__predictLightColor()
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
                self.__tickForStateChange()
                self.__follower.tickForLane(opt_block=True)
                self.__follower.tickForStopLine()
                stop_line_level = self.__control_base.stop_detector.getStopLineLevel()
        self.__control_base.optimizer.enableSpeedOptimization()

    def __handleLightStart(self):
        light_detected = False
        while True:
            sleep(self.UPD_PER)
            self.__tickForStateChange()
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
            self.__tickForStateChange()
            self.__aligner.tickForAlign()
            self.__obstacler.tickForObstacle()
            curr_dist = self.__aligner.getPassedDistance()
            if curr_dist > self.CHESSBOARD_DIST:
                return

    def __passShortLeftTurn(self):
        detect_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            self.__follower.tickForLane('left')
            passed_dist = self.__control_base.machine.getDistance() - detect_dist
            if passed_dist >= self.SHORT_LEFT_TURN_DIST:
                return

    def __blockForMissingMarkingsSpot(self, x, y):
        heading = self.__control_base.machine.getHeadingDeg()
        if self.MISS_SPOT_HEADING_RANGE[0] < heading < self.MISS_SPOT_HEADING_RANGE[1] and (
            self.__inZone(x, y, self.MISS_SPOTS[0], self.MISS_SPOT_RADIUS)):
            self.__control_base.logger.warn("Missing markings pattern detected")
            self.__transient.performTransient(self.__follower.getLastSteering(), self.MISS_SPOT_END_STEERING)
            self.__fixedSteeringWait(self.MISS_SPOT_PASS_DIST)
            self.__control_base.lane_tracker.resetSticking()
        if self.__inZone(x, y, self.MISS_SPOTS[1], self.MISS_SPOT_RADIUS):
            self.__adherence = 'right'
        else: self.__adherence = 'best'

    def __tickForDivergent(self, x, y):
        if self.__inZone(x, y, self.DIVERGENCE_SPOT, self.DEVERGENCE_RADIUS):
            if self.__navigator.getCurrentStep() < Localizer.LOCALIZATION_STEPS:
                self.__adherence = 'left'
            else:
                self.__adherence = 'right'

    def __tickForPreventiveLaneReset(self):
        if self.__control_base.lane_tracker.getWideLaneStatus() and (
            abs(self.__control_base.machine.getRelativeHeading()) < Intersection.HEADING_BACKLASH):
            self.__control_base.lane_tracker.requestStickingReset()

    def __fixedSteeringWait(self, thres_dist):
        detect_dist = self.__control_base.machine.getDistance()
        while True:
            self.__tickForStateChange()
            self.__obstacler.tickForObstacle()
            passed_dist = self.__control_base.machine.getDistance() - detect_dist
            if passed_dist >= thres_dist:
                return

    def __flushDetections(self):
        self.__control_base.object_detector.switchDetectionMode()
        self.__control_base.lane_tracker.resetLines()
        self.__control_base.stop_detector.resetStopLine()

    def __tickForStateChange(self):
        if self.__control_base.is_stop_signal():
            self.__control_base.call_exit_handler()
        elif self.__control_base.is_pause_signal():
            self.__control_base.manual_control_loop()

    @staticmethod
    def __inZone(current_x, current_y, target_spots, radius):
        for target_x, target_y in target_spots:
            if (current_x - target_x) ** 2 + (current_y - target_y) ** 2 < radius ** 2:
                return True
        return False