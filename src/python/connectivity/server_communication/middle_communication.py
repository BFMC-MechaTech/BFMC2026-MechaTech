from threading import Thread
from time import sleep

from auxiliary.ControlBase import ControlBase
from connectivity.server_communication.domain.sensor import Sensor
from connectivity.server_communication.domain.coordinate import Coordinate
from connectivity.server_communication.domain.road_objects import RoadObjects
from localization.object_localization.ObjectsPositioning import ObjectsPositioner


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
        objects = RoadObjects(self.__positioner.getRoadObjects())
        self.__stomp_websocket_client.send_message(objects, "/app/road-objects/create")        
        self.__send_objects_to_bfmc_server()

    def __send_objects_to_bfmc_server(self):
        objects = self.__positioner.getRoadObjects()
        for obj in objects:
            id = None
            if obj.name == RoadObjectType.STOP_SIGN.value: id = 1
            elif obj.name == RoadObjectType.PARKING_SIGN.value: id = 2
            elif obj.name == RoadObjectType.CROSSWALK_SIGN.value: id = 3
            elif obj.name == RoadObjectType.HIGHWAY_ENTRANCE_SIGN.value: id = 4
            elif obj.name == RoadObjectType.HIGHWAY_EXIT_SIGN.value: id = 5
            elif obj.name == RoadObjectType.ROUNDABOUT_SIGN.value: id = 6
            elif obj.name == RoadObjectType.ONE_WAY_ROAD_SIGN.value: id = 7
            elif obj.name == RoadObjectType.NO_ENTRY_ROAD_SIGN.value: id = 8
            elif obj.name == RoadObjectType.STATIC_CAR_ON_PARKING.value: id = 9
            elif obj.name == RoadObjectType.PEDESTRIAN_ON_CROSSWALK.value: id = 10
            elif obj.name == RoadObjectType.PEDESTRIAN_ON_ROAD.value: id = 11
            elif obj.name == RoadObjectType.ROADBLOCK.value: id = 12
            elif obj.name == RoadObjectType.TRAFFIC_LIGHT.value: id = 13
            elif obj.name == RoadObjectType.FOG.value: id = 14
            elif obj.name == RoadObjectType.TUNNEL.value: id = 15
            elif obj.name == RoadObjectType.RAMP.value: id = 16
            else: continue
            self.__control_base.traffic_server_client.send_road_object(id, obj.x, obj.y)

    def __gather_sensor_data(self) -> dict:
        gathered_data = self.__control_base.nucleo.getReadings().copy()
        gathered_data['measured speed'] = abs(gathered_data['measured speed'])
        del gathered_data['relative angle']
        del gathered_data['direction']
        return gathered_data