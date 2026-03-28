import math
from threading import Thread
from time import sleep

from auxiliary.ControlBase import ControlBase
from connectivity.server_communication.domain.sensor import Sensor
from connectivity.server_communication.domain.coordinate import Coordinate
from connectivity.server_communication.domain.road_objects import RoadObjects
from connectivity.server_communication.bosch_server_communication.road_object_type import RoadObjectType as BfmcRoadObjectType
from localization.object_localization.ObjectsPositioning import ObjectsPositioner

# Map positioner object names (lowercase, from detector) to BFMC server historyData IDs.
# Aligned with bosch_server_communication.road_object_type.RoadObjectType.
NAME_TO_BFMC_ID = {
    "stop": BfmcRoadObjectType.STOP_SIGN,
    "priority": BfmcRoadObjectType.PRIORITY_SIGN,
    "parking": BfmcRoadObjectType.PARKING_SIGN,
    "crosswalk": BfmcRoadObjectType.CROSSWALK_SIGN,
    "highway_entrance": BfmcRoadObjectType.HIGHWAY_ENTRANCE_SIGN,
    "highway_exit": BfmcRoadObjectType.HIGHWAY_EXIT_SIGN,
    "round-about": BfmcRoadObjectType.ROUNDABOUT_SIGN,
    "one-way": BfmcRoadObjectType.ONE_WAY_ROAD_SIGN,
    "no-entry": BfmcRoadObjectType.NO_ENTRY_ROAD_SIGN,
    "car": BfmcRoadObjectType.STATIC_CAR_ON_PARKING,
    "static_car_on_parking": BfmcRoadObjectType.STATIC_CAR_ON_PARKING,
    "pedestrian on crosswalk": BfmcRoadObjectType.PEDESTRIAN_ON_CROSSWALK,
    "pedestrian on road": BfmcRoadObjectType.PEDESTRIAN_ON_ROAD,
    "roadblock": BfmcRoadObjectType.ROADBLOCK,
    "light": BfmcRoadObjectType.TRAFFIC_LIGHT,
    "fog": BfmcRoadObjectType.FOG,
    "tunnel": BfmcRoadObjectType.TUNNEL,
    "ramp": BfmcRoadObjectType.RAMP,
}


class MiddleCommunicator:
    POLLING_PER = 0.12

    def __init__(self, websocket_client):
        self.__control_base = ControlBase()
        self.__positioner = ObjectsPositioner()
        self.__stomp_websocket_client = websocket_client

        self.__sender_thread = Thread(target=self.send_to_server, daemon=True)
        self.__prev_sensor_data = {}
        self.__prev_pos_data = (None, None)
        self.__running = False
        self.__start()

    def __del__(self):
        self.close()

    def close(self):
        self.__running = False
        self.__sender_thread.join()
        self.__control_base.logger.debug('Middle communication bridge closed')

    def send_to_server(self):
        while self.__running:
            sleep(self.POLLING_PER)
            self.__send_sensor_data()
            self.__send_coordinates()
            self.__send_objects()

    def __start(self):
        self.__running = True
        self.__sender_thread.start()
        self.__control_base.logger.debug('Middle communication bridge established')

    def __send_sensor_data(self):
        sensor_data = self.__gather_sensor_data()
        if sensor_data == self.__prev_sensor_data:
            return
        send_data = {key: value for key, value in sensor_data.items()}
        self.__prev_sensor_data = send_data

        send_data["rotation"] = self.__control_base.machine.getHeadingDeg()
        for key, value in send_data.items():
            message = Sensor(sensor_name=key, value=value)
            self.__stomp_websocket_client.send_message(message, "/app/sensors/create")
            if key == "rotation":
                self.__control_base.traffic_server_client.send_rotation(value)
            elif key == "measured speed":
                self.__control_base.traffic_server_client.send_speed(value)

    def __send_coordinates(self):
        pos_data = self.__control_base.machine.getPosition()
        if pos_data == self.__prev_pos_data:
            return
        self.__prev_pos_data = pos_data
        send_data = Coordinate(*pos_data)
        self.__stomp_websocket_client.send_message(send_data, "/app/coordinates/create")
        self.__control_base.traffic_server_client.send_position(*pos_data)

    def __send_objects(self):
        road_objects_list = self.__positioner.getRoadObjects()
        objects = RoadObjects(road_objects_list)
        self.__stomp_websocket_client.send_message(objects, "/app/road-objects/create")
        self.__send_objects_to_bfmc_server(road_objects_list)

    def __send_objects_to_bfmc_server(self, road_objects_list):
        # Road objects come from the environment via: ObjectDetectionProcessor (YOLO + depth)
        # -> getRelevantObjectsData() yields (name, depth, center_x); ObjectsPositioner
        # __localizeObjects() derives world (x, y), then getRoadObjects() returns RoadObject list.
        # Only send objects that have a BFMC type and valid localized coordinates.
        client = self.__control_base.traffic_server_client
        if client is None:
            return
        sent_ids = set()
        for obj in road_objects_list:
            bfmc_id = self.__resolve_bfmc_object_id(obj, road_objects_list)
            if bfmc_id is None:
                continue
            if not (isinstance(obj.x, (int, float)) and isinstance(obj.y, (int, float))):
                continue
            if not (math.isfinite(obj.x) and math.isfinite(obj.y)):
                continue
            client.send_road_object(int(bfmc_id), obj.x, obj.y)
            sent_ids.add(int(bfmc_id))

        # Some environment states are not always emitted as localized objects.
        # If available from perception/sensors, emit once at current position.
        env_bfmc_id = self.__resolve_environment_bfmc_id()
        if env_bfmc_id is not None and env_bfmc_id not in sent_ids:
            x, y = self.__control_base.machine.getPosition()
            client.send_road_object(int(env_bfmc_id), x, y)

    def __resolve_bfmc_object_id(self, obj, road_objects_list):
        obj_name = str(obj.name).strip().lower()
        normalized_name = obj_name.replace("-", "_").replace(" ", "_")

        # Lucy is the pedestrian class; classify context-aware for BFMC.
        if normalized_name == "lucy":
            if self.__is_pedestrian_on_crosswalk(obj, road_objects_list):
                return BfmcRoadObjectType.PEDESTRIAN_ON_CROSSWALK
            return BfmcRoadObjectType.PEDESTRIAN_ON_ROAD

        return NAME_TO_BFMC_ID.get(obj_name, NAME_TO_BFMC_ID.get(normalized_name))

    def __is_pedestrian_on_crosswalk(self, pedestrian_obj, road_objects_list):
        # 1) Lane tracker signal says we are on/near a crosswalk.
        crosswalk_lane = bool(self.__control_base.lane_tracker.getCrosswalkStatus())
        if crosswalk_lane:
            return True

        # 2) Perception sign stream currently reports a crosswalk.
        sign = str(self.__control_base.object_detector.getSign()).strip().lower()
        if sign == "crosswalk":
            return True

        # 3) Fallback: pedestrian localized near a crosswalk sign object.
        for obj in road_objects_list:
            obj_name = str(obj.name).strip().lower().replace("-", "_").replace(" ", "_")
            if obj_name != "crosswalk":
                continue
            dx = pedestrian_obj.x - obj.x
            dy = pedestrian_obj.y - obj.y
            if (dx * dx + dy * dy) <= (1.5 * 1.5):
                return True
        return False

    def __resolve_environment_bfmc_id(self):
        # The current detector classes do not include Fog/Tunnel/Ramp signs.
        # Tunnel is inferred from the upper TOF distance (same threshold as obstacle handling).
        upper_dist = self.__control_base.nucleo.getReadings("upper distance")
        if isinstance(upper_dist, (int, float)) and upper_dist > 0 and upper_dist < 35:
            return BfmcRoadObjectType.TUNNEL
        return None

    def __gather_sensor_data(self) -> dict:
        gathered_data = self.__control_base.nucleo.getReadings().copy()
        gathered_data['measured speed'] = abs(gathered_data['measured speed'])
        del gathered_data['relative angle']
        del gathered_data['direction']
        return gathered_data