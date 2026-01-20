from networkx import read_graphml
from threading import Lock
import numpy as np


class SpeedOptimizer:
    MIN_SPEED = 24
    MAX_SPEED = 36
    MAX_SPEED_BRANCH = 28
    REDUCTION_GAIN = 0.35

    def __init__(self, nucleo, corrector, logger):
        self.__nucleo = nucleo
        self.__corrector = corrector
        self.__logger = logger
        self.__track_graph = read_graphml('src/python/localization/TrackGraph.graphml')

        self.__corrector.setNodeChangeListener(self.__updateOptimalSpeed)
        self.__optimization_enabled = True
        self.__enable_lock = Lock()

    def enableSpeedOptimization(self):
        with self.__enable_lock:
            self.__optimization_enabled = True
        self.__logger.debug('Speed optimization enabled')

    def disableSpeedOptimization(self):
        with self.__enable_lock:
            self.__optimization_enabled = False
        self.__logger.debug('Speed optimization disabled')

    def __updateOptimalSpeed(self, current_node):
        with self.__enable_lock:
            enabled = self.__optimization_enabled
        if enabled:
            optimal_speed = self.__findOptimalSpeed(current_node)
            self.__logger.debug(f'Optimized speed setpoint: {optimal_speed}')
            self.__nucleo.setSpeedSetpoint(optimal_speed)

    def __findOptimalSpeed(self, current_node) -> int:
        nodes = self.__collectRegionNodes(current_node)
        coords = [self.__getNodeCoordinates(n) for n in nodes]
        curvature = self.__threePointsCurvature(coords[0], coords[1], coords[2])

        max_speed = self.MAX_SPEED
        if self.__hasUpcomingBranch(current_node):
            max_speed = self.MAX_SPEED_BRANCH
        speed = max_speed / (1 + self.REDUCTION_GAIN * curvature)
        speed = max(self.MIN_SPEED, min(max_speed, speed))
        return round(speed)

    def __hasUpcomingBranch(self, current_node) -> bool:
        node = current_node
        for _ in range(4):
            succ = self.__successors(node)
            if len(succ) > 1:
                return True
            if not succ:
                return False
            node = succ[0]
        return False

    def __collectRegionNodes(self, current_node) -> list:
        forward = self.__collectForwardNodes(current_node)
        if len(forward) == 3:
            return forward
        backward = self.__collectBackwardNodes(current_node, 3 - len(forward))
        return backward + forward

    def __collectForwardNodes(self, start_node) -> list:
        forward = [start_node]
        node = start_node
        for _ in range(2):
            succ = self.__successors(node)
            if not succ or len(succ) > 1:
                break
            node = succ[0]
            forward.append(node)
        return forward

    def __collectBackwardNodes(self, start_node, count) -> list:
        backward = []
        node = start_node
        for _ in range(count):
            preds = self.__predecessors(node)
            if not preds:
                break
            node = preds[0]
            backward.append(node)
        backward.reverse()
        return backward

    def __getNodeCoordinates(self, node) -> tuple:
        return float(self.__track_graph.nodes[node]['x']), float(self.__track_graph.nodes[node]['y'])

    def __successors(self, node) -> list:
        return list(self.__track_graph.successors(node))

    def __predecessors(self, node) -> list:
        return list(self.__track_graph.predecessors(node))

    @staticmethod
    def __threePointsCurvature(p1, p2, p3) -> float:
        p1, p2, p3 = np.array(p1), np.array(p2), np.array(p3)
        area = abs(np.cross(p2 - p1, p3 - p1)) / 2.0
        if area < 1e-9:
            return 0.0
        a = np.linalg.norm(p2 - p1)
        b = np.linalg.norm(p3 - p2)
        c = np.linalg.norm(p1 - p3)
        return 1.0 / ((a * b * c) / (4.0 * area))