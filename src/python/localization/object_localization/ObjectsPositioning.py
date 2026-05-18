import math
from networkx import read_graphml

from auxiliary.ControlBase import ControlBase
from localization.object_localization.TrackedObject import TrackedObject
from localization.object_localization.CarMovementSimulation import CarSimulator
from localization.PositionCorrection import PositionCorrector
from connectivity.server_communication.domain.road_object import RoadObject


class ObjectsPositioner:
    PARKING_SPOTS_LEVELS_Y = (0.57, 1.29)
    PARKING_SPOTS_LEVELS_X = (9.42, 10.24, 11.02, 11.79, 12.57)
    DIST_FROM_IMU_TO_FRONT = 230
    CAR_HALF_LENGTH = 190
    IMAGE_CENTER = 640

    MAX_HEADING_DIFF = math.pi / 4
    RIGHT_SHIFT_BIAS = 0.25
    NODE_SEARCH_FALLBACK_DIST = 0.25
    MARGIN_DXY_HUMBLE = 0.55
    MARGIN_DXY_FINE = 0.25
    MARGIN_DX_PARK_SPOT = 0.065
    ESTIMATION_ALLOWED_ZONE = 800
    PROPOSED_DEPTH = -25

    EST_ZONE_LEFT = IMAGE_CENTER - ESTIMATION_ALLOWED_ZONE // 2
    EST_ZONE_RIGHT = IMAGE_CENTER + ESTIMATION_ALLOWED_ZONE // 2

    def __init__(self):
        self.__control_base = ControlBase()
        self.__objects: dict[int, TrackedObject] = {}
        self.__track_graph = read_graphml('src/python/localization/rsc/main_track.graphml')
        self.__simulator = CarSimulator(self.__track_graph)

        self.__next_id = 0
        self.__front_car_node = None
        self.__parking_zone_active = False

    def getRoadObjects(self) -> list:
        self.__localizeObjects()
        road_objects = []
        for obj_id, obj in self.__objects.items():
            road_objects.append(
                RoadObject(
                    id=obj_id,
                    name=self.__toLowercaseString(obj.name),
                    x=obj.x, y=obj.y,
                    heading=obj.heading,
                    traffic_light_state=self.__toLowercaseString(obj.light_state),
                )
            )
        return road_objects

    def __localizeObjects(self):
        self.__updateSimulatedCar()
        present_dynamic_objects = set()
        self.__parking_zone_active = self.__control_base.isParkingZone()
        detections = self.__control_base.object_detector.getRelevantObjectsData()
        for name, depth, center_x in detections:
            if name == 'Lucy':
                present_dynamic_objects.add('Lucy')
                if depth is not None:
                    self.__handleDynamicObject('Lucy', depth, center_x)
                continue
            if name == 'Car':
                if self.__parking_zone_active:
                    if not self.__control_base.isParkingProcedure():
                        self.__handleStaticObject('Car', depth, center_x)
                    continue
                present_dynamic_objects.add('Car')
                if depth is not None:
                    self.__handleDynamicObject('Car', depth, center_x)
                continue
            if name == 'Highway_exit' and self.__parking_zone_active:
                continue
            self.__handleStaticObject(name, depth, center_x)
            if name == 'Parking' and center_x is not None:
                self.__handleStaticObject(name, depth, abs(self.IMAGE_CENTER - center_x))
        self.__cleanupDynamicObjects(present_dynamic_objects)
        self.__updateTrafficLightState()
        self.__erasePhantomCars()

    def __updateSimulatedCar(self):
        car_id = self.__simulator.getCarId()
        if car_id is None:
            return
        pose = self.__simulator.update()
        if pose is not None:
            obj = self.__objects.get(car_id)
            obj.x, obj.y, obj.heading = pose
            obj.source = 'simulation'
            return
        if car_id in self.__objects:
            del self.__objects[car_id]

    def __updateTrafficLightState(self):
        light_color = self.__control_base.object_detector.getLightColor()
        if not light_color:
            return
        car_x, car_y = self.__control_base.machine.getPosition()
        for obj in self.__objects.values():
            if obj.name == 'Light' and self.__isWithinMargin(car_x, car_y, obj.x, obj.y): 
                obj.light_state = light_color

    def __handleStaticObject(self, name, depth, center_x):
        derived = self.__derivePosition(depth, center_x, name)
        if derived is None:
            return
        x, y, source = derived
        if name == 'Car' and not self.__isValidParkedCarPosition(x):
            return
        obj = self.__findMatchingObject(name, x, y)
        if obj is None:
            self.__addObject(name, x, y, source)
            return
        if self.__parking_zone_active or obj.source == 'estimation' or source == 'depth':
            obj.heading = self.__defineObjectHeading(name, x, y)
            obj.source = source
            obj.x, obj.y = x, y

    def __handleDynamicObject(self, name, depth, center_x):
        side_shift = self.__findSideShift(center_x, depth)
        x, y = self.__findObjectCoordinates(depth, side_shift, name == 'Car')
        obj = self.__findMatchingObject(name, x, y)
        if obj is None:
            self.__addObject(name, x, y, 'depth')
            return
        obj.heading = self.__defineObjectHeading(name, x, y)
        obj.x = x
        obj.y = y

    def __cleanupDynamicObjects(self, present_objects):
        for obj_id, obj in list(self.__objects.items()):
            if obj.name not in ('Car', 'Lucy') or obj.name in present_objects:
                continue
            if obj.name == 'Car':
                if self.__control_base.isOvertakeProcess():
                    if self.__simulator.isActive():
                        continue
                    speed = self.__control_base.object_detector.getObstacleSpeed()
                    started = self.__simulator.start(
                        object_id=obj_id,
                        start_node=self.__front_car_node,
                        x=obj.x, y=obj.y,
                        speed=speed
                    )
                    if started:
                        debug_msg = f'Started car simulation with a speed of {round(speed * 100)} cm/s'
                        self.__control_base.logger.debug(debug_msg)
                        continue
                if self.__parking_zone_active:
                    continue
            self.__simulator.stop()
            del self.__objects[obj_id]

    def __derivePosition(self, depth, center_x, name) -> tuple:
        if depth is not None and name != 'Parking':
            side_shift = self.__findSideShift(center_x, depth)
            return (*self.__findObjectCoordinates(depth, side_shift, name == 'Car'), 'depth')
        if center_x is not None:
            in_right_zone = center_x > self.EST_ZONE_RIGHT
            in_left_zone = name in ('Car', 'Parking') and (center_x < self.EST_ZONE_LEFT)
            if in_right_zone or in_left_zone:
                side_shift = self.__findSideShift(center_x, self.PROPOSED_DEPTH)
                return (*self.__findObjectCoordinates(self.PROPOSED_DEPTH, side_shift, name == 'Car'), 'estimation')
        return None

    def __findObjectCoordinates(self, depth, side_shift, car_bias=False) -> tuple:
        x, y = self.__control_base.machine.getPosition()
        heading = self.__control_base.machine.getHeadingRad()
        bias = self.CAR_HALF_LENGTH if car_bias else 0
        total_depth = (depth + self.DIST_FROM_IMU_TO_FRONT + bias) / 1000

        tip_x = x + total_depth * math.sin(heading)
        tip_y = y + total_depth * math.cos(heading)

        dx = side_shift * math.cos(heading)
        dy = -side_shift * math.sin(heading)
        final_x, final_y = round(tip_x + dx, 2), round(tip_y + dy, 2)

        if car_bias and self.__parking_zone_active:
            level_index = 1 if side_shift < 0 else 0
            final_y = self.PARKING_SPOTS_LEVELS_Y[level_index]
        return (final_x, final_y)

    def __findSideShift(self, object_center_x, depth) -> float:
        pixel_deviation = object_center_x - self.IMAGE_CENTER
        meters_per_pixel = (2.1e-6 * depth) + 4.7e-4
        return pixel_deviation * meters_per_pixel

    def __isWithinMargin(self, x1, y1, x2, y2) -> bool:
        margin = self.MARGIN_DXY_FINE if self.__parking_zone_active else self.MARGIN_DXY_HUMBLE
        return abs(x1 - x2) <= margin and abs(y1 - y2) <= margin

    def __findMatchingObject(self, name, x, y) -> TrackedObject:
        for _, obj in self.__objects.items():
            if obj.name != name:
                continue
            if self.__isWithinMargin(obj.x, obj.y, x, y):
                return obj
        return None

    def __isValidParkedCarPosition(self, x) -> bool:
        for level_x in self.PARKING_SPOTS_LEVELS_X:
            if abs(x - level_x) <= self.MARGIN_DX_PARK_SPOT:
                return True
        return False

    def __erasePhantomCars(self):
        if self.__control_base.first_parking_detect:
            for obj_id, obj in list(self.__objects.items()):
                if obj.name == 'Car':
                    del self.__objects[obj_id]
            self.__control_base.first_parking_detect = False

    def __addObject(self, name, x, y, source):
        obj_id = self.__next_id
        self.__next_id += 1
        self.__objects[obj_id] = TrackedObject(
            name=name, x=x, y=y, source=source,
            heading=self.__defineObjectHeading(name, x, y),
            light_state=None
        )
        self.__control_base.logger.debug(f'New object on the map: {name}, source: {source}')

    def __defineObjectHeading(self, name, x, y) -> float:
        if name != 'Car':
            return 0
        if self.__parking_zone_active:
            return 90
        return round(math.degrees(self.__estimateFrontCarHeading(x, y)))

    def __estimateFrontCarHeading(self, x, y) -> float:
        car_heading = self.__control_base.machine.getHeadingRad()
        self.__updateCenterNode(x, y, car_heading)
        predecessors = list(self.__track_graph.predecessors(self.__front_car_node))
        successors = list(self.__track_graph.successors(self.__front_car_node))

        best_pred_id = self.__resolveNeighbor(predecessors, car_heading, False)
        best_succ_id = self.__resolveNeighbor(successors, car_heading, True)
        if best_pred_id is None or best_succ_id is None:
            return self.__control_base.machine.getHeadingRad()

        track_heading = PositionCorrector.findPointsHeading(self.__getNodeCoordinates(best_pred_id),
                                                            self.__getNodeCoordinates(best_succ_id))
        return self.__checkInternalHeadingFallback(track_heading, car_heading)

    def __resolveNeighbor(self, candidates, heading, is_successor) -> str:
        if not candidates:
            return None
        if len(candidates) == 1:
            return candidates[0]
        center_id = int(self.__front_car_node)
        target_id = str(center_id + 1 if is_successor else center_id - 1)
        if target_id in candidates:
            return target_id
        return self.__estimateBestNeighbour(candidates, is_successor, heading)

    def __estimateBestNeighbour(self, candidates, is_successor, current_heading) -> str:
        best_candidate = None
        min_diff = float('inf')
        center_coords = self.__getNodeCoordinates(self.__front_car_node)
        for cand in candidates:
            cand_coords = self.__getNodeCoordinates(cand)
            if is_successor:
                angle = PositionCorrector.findPointsHeading(center_coords, cand_coords)
            else:
                angle = PositionCorrector.findPointsHeading(cand_coords, center_coords)
            diff = PositionCorrector.findAngleDiff(angle, current_heading)
            if diff < min_diff:
                min_diff = diff
                best_candidate = cand
        return best_candidate

    def __checkInternalHeadingFallback(self, estimated_heading, car_heading) -> float:
        diff = PositionCorrector.findAngleDiff(estimated_heading, car_heading)
        if diff > self.MAX_HEADING_DIFF:
            return car_heading
        return (estimated_heading + math.pi) % (2 * math.pi) - math.pi

    def __getNodeCoordinates(self, node) -> tuple:
        return float(self.__track_graph.nodes[node]['x']), float(self.__track_graph.nodes[node]['y'])

    def __updateCenterNode(self, x, y, heading):
        shifted_x = x + self.RIGHT_SHIFT_BIAS * math.cos(heading)
        shifted_y = y - self.RIGHT_SHIFT_BIAS * math.sin(heading)

        def dist(node_id):
            nx, ny = self.__getNodeCoordinates(node_id)
            return math.hypot(shifted_x - nx, shifted_y - ny)

        if self.__front_car_node is not None and self.__front_car_node in self.__track_graph:
            candidates = {self.__front_car_node}
            candidates |= set(self.__track_graph.successors(self.__front_car_node))
            best = min(candidates, key=dist)
            if dist(best) < self.NODE_SEARCH_FALLBACK_DIST: 
                self.__front_car_node = best
                return
        self.__front_car_node = min(self.__track_graph.nodes, key=dist)

    @staticmethod
    def __toLowercaseString(str):
        if str is not None:
            return str[0].lower() + str[1:]
        return None