import json
import math
import networkx as nx
from threading import Event
from time import time

from motion.Intersection import Turns
from auxiliary.ControlBase import ControlBase
from localization.KinematicModel import Directions


class Localizer:
    LOCALIZATION_STEPS = 10
    POINTS_TO_COLLECT = 7
    COLLECTION_TIMEOUT = 12
    TRANS_NODE = '151'  # 189
    USED_PATH = 'MainPathMaxima'
    MAIN_PATH = (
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
        (Turns.LEFT_TURN, 24),
        (Turns.LEFT_TURN, 19),
        (Turns.FORWARD, 23),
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
        (Turns.FORWARD, 18),
        (Turns.RIGHT_TURN, 19)
    )

    MAIN_PATH_EXT = (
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

    MAIN_PATH_MAXIMA = (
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

    MAIN_PATH_MAXIMA2 = (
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

    def __init__(self):
        self.__control_base = ControlBase()
        self.__control_base.traffic_server_client.subscribe("/GPS", self.__gpsCallback)
        self.__track_graph = nx.read_graphml('src/python/localization/rsc/main_track.graphml')
        with open('src/python/localization/rsc/turn_rules.json') as f:
            self.__turn_rules = json.load(f)
        with open('src/python/localization/rsc/paths.json') as f:
            self.__path_coords = json.load(f)[self.USED_PATH]

        self.__collected_points = []
        self.__collection_event = Event()

    def __gpsCallback(self, message):
        if len(self.__collected_points) >= self.POINTS_TO_COLLECT:
            return
        data = json.loads(message)
        if "x" in data and "y" in data:
            self.__collected_points.append((float(data["x"]), float(data["y"])))
            if len(self.__collected_points) == self.POINTS_TO_COLLECT:
                self.__collection_event.set()

    def composePath(self) -> tuple:
        start_time = time()
        self.__collection_event.wait(self.COLLECTION_TIMEOUT) 
        if time() - start_time >= self.COLLECTION_TIMEOUT:
            return None
        self.__control_base.traffic_server_client.unsubscribe("/GPS")
        avg_x, avg_y = self.__findAveragePosition()
        start_node = self.__findClosestNode(avg_x, avg_y)
        nodes = nx.dijkstra_path(
            self.__track_graph,
            source=start_node,
            target=self.TRANS_NODE
        )
        direction = self.__determineDirection(start_node, nodes[1])
        self.__control_base.machine.initializeStartingPoint(direction, (avg_x, avg_y))
        route_coords = [self.__getNodeCoordinates(n) for n in nodes[1:]] + self.__path_coords
        self.__control_base.send_route_coordinates(route_coords)
        self.__control_base.logger.info('Localization complete!')
        return self.__deriveCommands(nodes) + self.MAIN_PATH_MAXIMA

    def __findAveragePosition(self) -> tuple:
        avg_x = sum(p[0] for p in self.__collected_points) / self.POINTS_TO_COLLECT
        avg_y = sum(p[1] for p in self.__collected_points) / self.POINTS_TO_COLLECT
        return avg_x, avg_y

    def __findClosestNode(self, x, y) -> str:

        def dist(node_id):
            nx, ny = self.__getNodeCoordinates(node_id)
            return math.hypot(x - nx, y - ny)
        
        return min(self.__track_graph.nodes, key=dist)

    def __determineDirection(self, start_node, next_node) -> Directions:
        best_vector = self.__findBestMovementVector(start_node, next_node)
        if not best_vector:
            return Directions.NORTH
        dx, dy = best_vector
        if abs(dx) > abs(dy):
            return Directions.EAST if dx > 0 else Directions.WEST
        else:
            return Directions.NORTH if dy > 0 else Directions.SOUTH

    def __findBestMovementVector(self, start_node, next_node) -> tuple:
        candidates = self.__collectVectorCandidates(start_node, next_node)
        if not candidates:
            return None
        if len(candidates) == 1:
            return candidates[0]
        v1, v2 = candidates[0], candidates[1]
        return v1 if self.__findDeviationScore(v1) <= self.__findDeviationScore(v2) else v2

    def __collectVectorCandidates(self, start_node, next_node) -> list:
        start_x, start_y = self.__getNodeCoordinates(start_node)
        candidates = []
        if next_node:
            nx, ny = self.__getNodeCoordinates(next_node)
            candidates.append((nx - start_x, ny - start_y))
        predecessors = self.__predecessors(start_node)
        if len(predecessors) == 1:
            px, py = self.__getNodeCoordinates(predecessors[0])
            candidates.append((start_x - px, start_y - py))
        return candidates

    def __findDeviationScore(self, vector):
        dx, dy = abs(vector[0]), abs(vector[1])
        return min(dx, dy) / max(dx, dy) if max(dx, dy) != 0 else 0

    def __deriveCommands(self, nodes) -> tuple:
        result = []
        for idx, node in enumerate(nodes):
            if node not in self.__turn_rules:
                continue
            entry = self.__turn_rules[node]
            turn = None
            for rule in entry["rules"]:
                future_node = self.__future(nodes, idx, rule["offset"])
                if future_node == rule["future"]:
                    turn = Turns[rule["turn"]]
                    break
            result.append((turn, entry["stop_id"]))
        return tuple(result)

    def __future(self, nodes, index, offset) -> str:
        target = index + offset
        if target < len(nodes):
            return nodes[target]
        return None

    def __getNodeCoordinates(self, node) -> tuple:
        return float(self.__track_graph.nodes[node]['x']), float(self.__track_graph.nodes[node]['y'])

    def __predecessors(self, node) -> list:
        return list(self.__track_graph.predecessors(node))