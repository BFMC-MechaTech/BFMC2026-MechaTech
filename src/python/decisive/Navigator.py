import json

from auxiliary.ControlBase import ControlBase
from auxiliary.KinematicModel import Directions
from motion.Intersection import Turns
from motion.Roundabout import Exits


class Navigator:

    STARTING_POINT = 'start'
    FULL_PATH = (
        (Turns.FORWARD, 0),
        (None, 1),
        (Turns.RIGHT_TURN, 4),
        (Turns.RIGHT_TURN, 6),
        (Turns.RIGHT_TURN, 8),
        (Turns.LEFT_TURN, 10),
        (Turns.RIGHT_TURN, 15),
        (Turns.LEFT_TURN, 18),
        (Turns.FORWARD, 25),
        (Turns.RIGHT_TURN, 37),
        (Turns.RIGHT_TURN, 35),
        (Turns.LEFT_TURN, 29),
        (Turns.LEFT_TURN, 24),
        (Turns.LEFT_TURN, 19),
        (Turns.FORWARD, 23),
        (Turns.FORWARD, 41),
        (Turns.FORWARD, 43),
        (Turns.CROSSWALK, 44),
        (Turns.FORWARD, 0),
        (None, 1),
        (Turns.FORWARD, 4),
        (None, 34),
        (Turns.FORWARD, 33),
        (Turns.FORWARD, 32),
        (Turns.FORWARD, 30)
    )

    ARENA_PATH = (
        (None, 34),
        (Turns.RIGHT_TURN, 33),
        (Turns.RIGHT_TURN, 17),
        (Turns.RIGHT_TURN, 14),
        (Turns.LEFT_TURN, 9),
        (Turns.LEFT_TURN, 7)
    )

    def __init__(self):
        self.__control_base = ControlBase()
        self.__logger = self.__control_base.logger
        self.__path = self.FULL_PATH
        self.__step = 0

        self.__setStartingPoint()
        with open('src/python/decisive/rsc/StopLines.json') as f:
            self.__stop_lines = json.load(f)
        self.__ignored_stop_lines = [
            '0', '10', '11', '23', '41', '43'
        ]

    def getNextTurn(self) -> Turns | None:
        direction = self.__control_base.machine.getDirection()
        if self.__step >= len(self.__path):
            self.__control_base.call_exit_handler()

        turn, stop_line_id = self.__path[self.__step]
        match, position = self.__matchStopLine(direction, stop_line_id)
        if match:
            self.__control_base.machine.injectCoordinates(position)
            self.__step += 1
            return turn, self.__checkForIgnore(turn, stop_line_id)
        if self.__step > 0:
            prev_turn, prev_id = self.__path[self.__step - 1]
            match_prev, position_prev = self.__matchStopLine(direction, prev_id)
            if match_prev:
                self.__logger.warn('Still at previous stop line')
                self.__control_base.machine.injectCoordinates(position_prev)
                return prev_turn, self.__checkForIgnore(prev_turn, prev_id)
        self.__logger.error("Direction doesn't match")
        return None, False

    def turnToExit(self, turn: Turns) -> Exits:
        return {
            Turns.RIGHT_TURN: Exits.RIGHT_EXIT,
            Turns.FORWARD: Exits.FORWARD_EXIT,
            Turns.LEFT_TURN: Exits.LEFT_EXIT,
        }.get(turn, Exits.TURNAROUND)
    
    def restorePrevStep(self):
        self.__step -= 1

    def __matchStopLine(self, direction, stop_line_id) -> tuple[bool, tuple | None]:
        result = self.__getStopLineInfo(stop_line_id)
        if not result:
            self.__logger.error(f'No data for stop line {stop_line_id}')
            return True, None
        expected_dir, position = result
        if direction == expected_dir:
            self.__logger.warn(f'Direction matches stop line {stop_line_id}')
            return True, position
        return False, position

    def __getStopLineInfo(self, stop_line_id) -> tuple[Directions, tuple[float, float]] | None:
        key = str(stop_line_id)
        if key not in self.__stop_lines:
            return None
        data = self.__stop_lines[key]
        return Directions[data['approach']], data['position']
    
    def __checkForIgnore(self, turn, stop_line_id) -> bool:
        if turn == Turns.FORWARD and str(stop_line_id) in self.__ignored_stop_lines:
            return True
        return False

    def __setStartingPoint(self):
        with open('src/python/decisive/rsc/StartingPoints.json') as f:
            data = json.load(f).get(self.STARTING_POINT)
        if data is not None:
            direction, coordinates = Directions[data['approach']], data['position']
            self.__control_base.machine.initializeStartingPoint(direction, coordinates)
            self.__logger.debug(f'Coordinates initialized to {coordinates}')
            self.__logger.debug(f'Direction initialized to {direction.name}')