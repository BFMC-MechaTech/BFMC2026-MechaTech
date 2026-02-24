import math
from threading import Thread
from networkx import read_graphml
from time import sleep

from localization.KinematicModel import Directions


class PositionCorrector:
    UPD_PER = 0.025
    CORR_UPD_DIST_PER = 0.12
    MAX_HEADING_ERROR = 45
    MAX_CONTINUITY_DIST = 0.5
    FORCED_APPROACH_DIST = 0.65
    DISTANCE_PENALTY_MULT = 2

    def __init__(self, kinematic_model, logger):
        self.__machine = kinematic_model
        self.__logger = logger
        self.__track_graph = read_graphml('src/python/localization/rsc/qualification_track.graphml')
        self.__prev_node = None

        self.__new_node_callback = None
        self.__correction_thread = Thread(target=self.__updatePositionCorrection)
        self.__corrector_running = True
        self.__correction_enabled = True

        self.__force_approach = False
        self.__forced_node = None
        self.__forced_init_dist = 0
        self.__last_update_dist = 0
        self.__disable_dist = None

    def startCorrection(self):
        self.__logger.debug('Position correction thread started')
        self.__correction_thread.start()

    def stopCorrection(self):
        self.__corrector_running = False
        self.__correction_thread.join()
        self.__logger.debug('Position correction thread closed')

    def enableCorrection(self, fix_approach=False):
        self.__last_update_dist = self.__machine.getDistance()
        self.__force_approach = fix_approach
        self.__correction_enabled = True
        self.__disable_dist = None
        self.__logger.debug('Position correction enabled')

    def disableCorrection(self):
        self.__correction_enabled = False
        self.__logger.debug('Position correction disabled')

    def disableForDistance(self, distance):
        self.disableCorrection()
        self.__disable_dist = distance

    def setNodeChangeListener(self, callback_function):
        self.__new_node_callback = callback_function

    def correctAtHighway(self, entering=True):
        self.__correction_enabled = False
        direction = self.__machine.getDirection()
        nodes = {
            Directions.WEST: ('253', '274'),  # west, ('399', '461'),
            Directions.EAST: ('3','25')       # east, ('421', '481')
        }
        if direction in nodes:
            node_id = nodes[direction][0 if entering else 1]
            # self.__machine.injectRelativeHeading(0)
            self.__machine.injectCoordinates(self.__getNodeCoordinates(node_id))

    def __tickForEnable(self):
        if self.__disable_dist is None:
            return
        if self.__machine.getDistance() - self.__last_update_dist > self.__disable_dist:
            self.__disable_dist = None
            self.enableCorrection()

    def __updatePositionCorrection(self):
        last_notified_node = None
        while self.__corrector_running:
            sleep(self.UPD_PER)
            if self.__correction_enabled:
                curr_distance = self.__machine.getDistance()
                if curr_distance - self.__last_update_dist > self.CORR_UPD_DIST_PER:
                    x, y = self.__machine.getPosition()
                    self.__machine.injectCoordinates(self.__correctPosition(x, y, curr_distance))
                    self.__last_update_dist = curr_distance

                    if self.__prev_node is not None and self.__prev_node != last_notified_node:
                        last_notified_node = self.__prev_node
                        if self.__new_node_callback is not None:
                            self.__new_node_callback(last_notified_node)
                continue
            self.__tickForEnable()

    def __correctPosition(self, x, y, curr_distance) -> tuple:
        if self.__forced_node is not None:
            proj_x, proj_y = self.__projectPointOntoSegment(x, y, self.__forced_node)
            if curr_distance - self.__forced_init_dist > self.FORCED_APPROACH_DIST:
                self.__prev_node = str(self.__forced_node)
                self.__forced_node = None
            return proj_x, proj_y

        best_node, heading_error = self.__estimateNextNode(x, y)
        if heading_error > math.radians(self.MAX_HEADING_ERROR):
            return x, y

        proj_x, proj_y = self.__projectPointOntoSegment(x, y, best_node)
        return proj_x, proj_y

    def __estimateNextNode(self, x, y) -> tuple:
        if self.__prev_node is None:
            self.__prev_node = self.__findClosestNode(x, y)

        successors = self.__successors(self.__prev_node)
        if not successors:
            return self.__prev_node, 0

        best_node, best_heading_error = self.__selectBestNode(successors, x, y, self.__prev_node)
        if not self.__isPointOnSegment(x, y, best_node):
            closest_node = self.__findClosestNode(x, y, best_node)
            successors = self.__successors(closest_node)
            if successors:
                best_node, best_heading_error = self.__selectBestNode(successors, x, y, closest_node)
                self.__prev_node = closest_node
        if self.__force_approach:
            self.__forced_init_dist = self.__machine.getDistance()
            self.__forced_node = best_node
            self.__force_approach = False

        return best_node, best_heading_error

    def __selectBestNode(self, successors, x, y, from_node) -> tuple:
        candidates = []
        for s in successors:
            segment_heading = self.findPointsHeading(
                self.__getNodeCoordinates(from_node),
                self.__getNodeCoordinates(s)
            )

            heading_error = self.findAngleDiff(segment_heading, self.__machine.getHeadingRad())
            dist_to_raw = self.__distanceToNode(x, y, s) * self.DISTANCE_PENALTY_MULT
            score = (heading_error + dist_to_raw) if not self.__force_approach else heading_error
            candidates.append((score, s, heading_error))

        _, best_node, best_heading_error = min(candidates, key=lambda c: c[0])
        return best_node, best_heading_error

    def __isPointOnSegment(self, x, y, best_node) -> bool:
        ax, ay = self.__getNodeCoordinates(self.__prev_node)
        bx, by = self.__getNodeCoordinates(best_node)
        proj_len = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / math.hypot(bx - ax, by - ay) ** 2
        return 0 <= proj_len <= 1 and math.hypot(x - ax, y - ay) <= self.MAX_CONTINUITY_DIST

    def __projectPointOntoSegment(self, x, y, best_node) -> tuple:
        ax, ay = self.__getNodeCoordinates(self.__prev_node)
        bx, by = self.__getNodeCoordinates(best_node)
        seg_vec_x = bx - ax
        seg_vec_y = by - ay
        seg_len = math.hypot(seg_vec_x, seg_vec_y)
        if seg_len == 0:
            return x, y

        seg_vec_x /= seg_len
        seg_vec_y /= seg_len
        proj_len = (x - ax) * seg_vec_x + (y - ay) * seg_vec_y
        return ax + proj_len * seg_vec_x, ay + proj_len * seg_vec_y

    def __findClosestNode(self, x, y, next_node=None) -> str:

        def dist(node_id):
            nx, ny = self.__getNodeCoordinates(node_id)
            return math.hypot(x - nx, y - ny)

        if next_node is not None and next_node in self.__track_graph:
            if dist(next_node) < self.CORR_UPD_DIST_PER: 
                return next_node
        return min(self.__track_graph.nodes, key=dist)

    def __getNodeCoordinates(self, node) -> tuple:
        return float(self.__track_graph.nodes[node]['x']), float(self.__track_graph.nodes[node]['y'])

    def __distanceToNode(self, x, y, node) -> float:
        node_x, node_y = self.__getNodeCoordinates(node)
        return math.hypot(x - node_x, y - node_y)

    def __successors(self, node):
        return list(self.__track_graph.successors(node))

    @staticmethod
    def findAngleDiff(a, b) -> float:
        diff = (a - b + math.pi) % (2 * math.pi) - math.pi
        return abs(diff)

    @staticmethod
    def findPointsHeading(p1, p2) -> float:
        return math.atan2(p2[0] - p1[0], p2[1] - p1[1])