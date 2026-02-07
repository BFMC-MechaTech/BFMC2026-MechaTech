import math
from time import time


class CarSimulator:
    MAX_SIM_DISTANCE = 3

    def __init__(self, track_graph):
        self.__graph = track_graph
        self.__reset()

    def start(self, object_id, start_node, x, y, speed) -> bool:
        next_node = self.__resolveSequentialNode(start_node)
        prev_node = self.__resolveSequentialNode(start_node, next=False)
        if next_node is None and prev_node is None:
            return False
        self.__edge, self.__offset = self.__calculateInitialPosition(
            start_node, next_node, prev_node, x, y
        )
        self.__initializeTrackingState(object_id, speed)
        return True

    def update(self):
        if not self.__active:
            return None
        now = time()
        distance = self.__speed * (now - self.__last_time)
        self.__last_time = now
        self.__traveled += distance
        if self.__traveled > self.MAX_SIM_DISTANCE:
            self.__reset()
            return None
        if not self.__advance(distance):
            self.__reset()
            return None
        return self.__computePose()

    def stop(self):
        self.__reset()

    def isActive(self) -> bool:
        return self.__active

    def getCarId(self) -> int:
        return self.__car_id

    def __advance(self, distance) -> bool:
        while distance > 0:
            remaining = self.__edgeLength(self.__edge) - self.__offset
            if distance < remaining:
                self.__offset += distance
                return True
            distance -= remaining
            self.__offset = 0
            next_node = self.__edge[1]
            successor = self.__resolveSequentialNode(next_node)
            if successor is None:
                return False
            self.__edge = (next_node, successor)
        return True

    def __computePose(self):
        x1, y1 = self.__getNodeCoordinates(self.__edge[0])
        x2, y2 = self.__getNodeCoordinates(self.__edge[1])
        length = self.__edgeLength(self.__edge)
        t = self.__offset / length if length > 0 else 0
        x = x1 + t * (x2 - x1)
        y = y1 + t * (y2 - y1)
        heading = (math.atan2(x2 - x1, y2 - y1) + math.pi) % (2 * math.pi) - math.pi
        return round(x, 2), round(y, 2), round(math.degrees(heading))

    def __calculateInitialPosition(self, start_node, next_node, prev_node, x, y):
        dist_next = self.__findDistanceToNode(next_node, x, y)
        dist_prev = self.__findDistanceToNode(prev_node, x, y)
        dist_from_start = self.__findDistanceToNode(start_node, x, y)
        if dist_next < dist_prev:
            edge = (start_node, next_node)
            offset = dist_from_start
        else:
            edge = (prev_node, start_node)
            edge_len = self.__edgeLength(edge)
            offset = edge_len - dist_from_start
        return edge, offset

    def __findDistanceToNode(self, node, x, y):
        if node is None:
            return float('inf')
        nx, ny = self.__getNodeCoordinates(node)
        return math.hypot(x - nx, y - ny)

    def __initializeTrackingState(self, object_id, speed):
        self.__speed = speed / 100
        self.__last_time = time()
        self.__traveled = 0
        self.__car_id = object_id
        self.__active = True

    def __resolveSequentialNode(self, center_node, next=True):
        if next:
            candidates = list(self.__graph.successors(center_node))
        else:
            candidates = list(self.__graph.predecessors(center_node))
        if not candidates:
            return None
        target_id = str(int(center_node) + 1) if next else str(int(center_node) - 1)
        if target_id in candidates:
            return target_id
        return None

    def __edgeLength(self, edge) -> float:
        n1, n2 = edge
        x1, y1 = self.__getNodeCoordinates(n1)
        x2, y2 = self.__getNodeCoordinates(n2)
        return math.hypot(x2 - x1, y2 - y1)

    def __getNodeCoordinates(self, node: str):
        n = self.__graph.nodes[node]
        return float(n['x']), float(n['y'])

    def __reset(self):
        self.__active = False
        self.__car_id = None
        self.__edge = None
        self.__offset = 0
        self.__speed = 0
        self.__last_time = 0
        self.__traveled = 0