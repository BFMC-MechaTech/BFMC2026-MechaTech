import json

from auxiliary.ControlBase import ControlBase
from localization.KinematicModel import Directions
from motion.Intersection import Turns
from motion.Roundabout import Exits


class Navigator:
    STARTING_POINT = '2' # 10
    USED_PATH = 'MainPathMaxima'
    TEST_PATH = (
        (Turns.FORWARD, 26),
        (Turns.RIGHT_TURN, 14),
        (Turns.FORWARD, 9),
        (Turns.FORWARD, 8),
        (Turns.RIGHT_TURN, 5),
        (None, 34),
        (Turns.FORWARD, 33),
        (Turns.FORWARD, 32),
        (Turns.LEFT_TURN, 30),
        (Turns.RIGHT_TURN, 37),
        (Turns.RIGHT_TURN, 35),
        (Turns.LEFT_TURN, 29),
        (Turns.RIGHT_TURN, 24),
        (Turns.RIGHT_TURN, 21),
        (Turns.RIGHT_TURN, 27),
        (Turns.FORWARD, 30),
        (Turns.LEFT_TURN, 28),
        (Turns.FORWARD, 41),
        (Turns.FORWARD, 43),
        (None, 44),
        (Turns.FORWARD, 0),
        (None, 1),
        (Turns.RIGHT_TURN, 4),
        (Turns.FORWARD, 6),
        (Turns.FORWARD, 7),
        (Turns.LEFT_TURN, 10),
        (Turns.RIGHT_TURN, 15),
        (Turns.LEFT_TURN, 18),
        (Turns.LEFT_TURN, 25),
        (Turns.LEFT_TURN, 31),
        (Turns.LEFT_TURN, 26),
        (Turns.FORWARD, 18),
        (Turns.RIGHT_TURN, 19)
    )

    FALLBACK_PATH = (
        (Turns.FORWARD, 26),
        (Turns.RIGHT_TURN, 14),
        (Turns.FORWARD, 9),
        (Turns.FORWARD, 8),
        (Turns.RIGHT_TURN, 5),
        (None, 34),
        (Turns.FORWARD, 33),
        (Turns.FORWARD, 32),
        (Turns.LEFT_TURN, 30),
        (Turns.RIGHT_TURN, 37),
        (Turns.RIGHT_TURN, 35),
        (Turns.LEFT_TURN, 29),
        (Turns.RIGHT_TURN, 24),
        (Turns.RIGHT_TURN, 21),
        (Turns.RIGHT_TURN, 27),
        (Turns.FORWARD, 30),
        (Turns.LEFT_TURN, 28),
        (Turns.FORWARD, 41),
        (Turns.FORWARD, 43),
        (None, 44),
        (Turns.FORWARD, 0),
        (None, 1),
        (Turns.RIGHT_TURN, 4),
        (Turns.FORWARD, 6),
        (Turns.FORWARD, 7),
        (Turns.LEFT_TURN, 10),
        (Turns.RIGHT_TURN, 15),
        (Turns.LEFT_TURN, 18),
        (Turns.LEFT_TURN, 25),
        (Turns.RIGHT_TURN, 31),
        (Turns.RIGHT_TURN, 39),
        (Turns.RIGHT_TURN, 42),
        (Turns.FORWARD, 36),
        (Turns.LEFT_TURN, 24),
        (Turns.RIGHT_TURN, 19)
    )

    FALLBACK_PATH2 = (
        (Turns.FORWARD, 43),
        (Turns.FORWARD, 40),
        (Turns.RIGHT_TURN, 17),
        (Turns.RIGHT_TURN, 14),
        (Turns.FORWARD, 9),
        (Turns.FORWARD, 8),
        (Turns.RIGHT_TURN, 5),
        (None, 34),
        (Turns.FORWARD, 33),
        (Turns.FORWARD, 32),
        (Turns.LEFT_TURN, 30),
        (Turns.RIGHT_TURN, 37),
        (Turns.RIGHT_TURN, 35),
        (Turns.LEFT_TURN, 29),
        (Turns.RIGHT_TURN, 24),
        (Turns.RIGHT_TURN, 21),
        (Turns.RIGHT_TURN, 27),
        (Turns.FORWARD, 30),
        (Turns.LEFT_TURN, 28),
        (Turns.FORWARD, 41),
        (Turns.FORWARD, 43),
        (None, 44),
        (Turns.FORWARD, 0),
        (None, 1),
        (Turns.RIGHT_TURN, 4),
        (Turns.FORWARD, 6),
        (Turns.FORWARD, 7),
        (Turns.LEFT_TURN, 10),
        (Turns.RIGHT_TURN, 15),
        (Turns.LEFT_TURN, 18),
        (Turns.LEFT_TURN, 25),
        (Turns.RIGHT_TURN, 31),
        (Turns.RIGHT_TURN, 39),
        (Turns.RIGHT_TURN, 42),
        (Turns.FORWARD, 36),
        (Turns.LEFT_TURN, 24),
        (Turns.RIGHT_TURN, 19)
    )

    ALLBACK_PATH = (
        (Turns.FORWARD, 40),
        (Turns.RIGHT_TURN, 17),
    )

    def __init__(self):
        self.__control_base = ControlBase()
        self.__logger = self.__control_base.logger
        self.__path = self.ALLBACK_PATH
        self.__step = 0

        with open('src/python/decisive/rsc/stop_lines.json') as f:
            self.__stop_lines = json.load(f)
        with open('src/python/localization/rsc/paths.json') as f:
            self.__path_coords = json.load(f)[self.USED_PATH]
        self.__passive_pass_stop_lines = [
            '0', '10', '11', '23', '41', '43'
        ]

    def setPath(self, path):
        self.__path = path

    def predefinePath(self):
        self.__setStartingPoint()
        self.__control_base.send_route_coordinates(self.__path_coords)

    def getNextTurn(self) -> Turns | None:
        direction = self.__control_base.machine.getDirection()
        if self.__step >= len(self.__path):
            self.__control_base.call_exit_handler()

        turn, stop_line_id = self.__path[self.__step]
        match, position = self.__matchStopLine(direction, stop_line_id)
        if match:
            self.__control_base.machine.injectCoordinates(position)
            self.__step += 1
            return turn, self.__checkForPassivePass(turn, stop_line_id), stop_line_id
        if self.__step > 0:
            prev_turn, prev_id = self.__path[self.__step - 1]
            match_prev, position_prev = self.__matchStopLine(direction, prev_id)
            if match_prev:
                self.__logger.warn('Still at previous stop line')
                self.__control_base.machine.injectCoordinates(position_prev)
                return prev_turn, self.__checkForPassivePass(prev_turn, prev_id), stop_line_id
        self.__logger.error("Direction doesn't match")
        return None, False, stop_line_id

    def getCurrentStep(self) -> int:
        return self.__step

    def __matchStopLine(self, direction, stop_line_id) -> tuple:
        result = self.__getStopLineInfo(stop_line_id)
        if not result:
            self.__logger.error(f'No data for stop line {stop_line_id}')
            return True, None
        expected_dir, position = result
        if direction == expected_dir:
            self.__logger.bang(f'Direction matches stop line {stop_line_id}')
            return True, position
        return False, position

    def __getStopLineInfo(self, stop_line_id) -> tuple:
        key = str(stop_line_id)
        if key not in self.__stop_lines:
            return None
        data = self.__stop_lines[key]
        return Directions[data['approach']], data['position']

    def __checkForPassivePass(self, turn, stop_line_id) -> bool:
        if turn == Turns.FORWARD and str(stop_line_id) in self.__passive_pass_stop_lines:
            return True
        return False

    def __setStartingPoint(self):
        with open('src/python/decisive/rsc/starting_points.json') as f:
            data = json.load(f).get(self.STARTING_POINT)
        if data is not None:
            direction, coordinates = Directions[data['approach']], data['position']
            self.__control_base.machine.initializeStartingPoint(direction, coordinates)

    @staticmethod
    def turnToExit(turn: Turns) -> Exits:
        return {
            Turns.RIGHT_TURN: Exits.RIGHT_EXIT,
            Turns.FORWARD: Exits.FORWARD_EXIT,
            Turns.LEFT_TURN: Exits.LEFT_EXIT,
        }.get(turn, Exits.TURNAROUND)