import numpy as np

from connectivity.server_communication.bfmc_object_mapping.bfmc_object_id import BfmcObjectId


class BfmcObjectMapper:
    ZONES = {
        "ramp": ((5.94, 12.2), (5.94, 11.6), (1.37, 12.2), (1.37, 11.6)),
        "tunnel": ((1.97, 11.5), (1.97, 8.2), (5.3, 11.5), (5.3, 8.2)),
    }

    def __init__(self, control_base):
        self.__control_base = control_base

    def map_zone_object_to_bfmc_object(self) -> tuple[int, float, float]:
        car_position = self.__control_base.machine.getPosition()
        if self.__is_car_in_zone(car_position, self.ZONES.get("ramp")):
            return BfmcObjectId.RAMP.id, car_position[0], car_position[1]
        if self.__is_car_in_zone(car_position, self.ZONES.get("tunnel")):
            return BfmcObjectId.TUNNEL.id, car_position[0], car_position[1]
        return None, None, None

    def map_object_to_bfmc_object(self, obj) -> tuple[int, float, float]:
        if obj.name == "lucy":
            if self.__control_base.lane_tracker.getCrosswalkStatus():
                return BfmcObjectId.PEDESTRIAN_ON_CROSSWALK.id, obj.x, obj.y
            return BfmcObjectId.PEDESTRIAN_ON_ROAD.id, obj.x, obj.y
        if obj.name == "car" and self.__control_base.isParkingZone():
            return BfmcObjectId.STATIC_CAR_ON_PARKING.id, obj.x, obj.y

        bfmc_enum = BfmcObjectId.from_name(obj.name)
        if bfmc_enum is None:
            return None, None, None
        return bfmc_enum.id, obj.x, obj.y

    def __is_car_in_zone(self, car_position, zone):
        if not car_position:
            return False
        x_coordinates = [point[0] for point in zone]
        y_coordinates = [point[1] for point in zone]
        min_x, max_x = min(x_coordinates), max(x_coordinates)
        min_y, max_y = min(y_coordinates), max(y_coordinates)
        return min_x <= car_position[0] <= max_x and min_y <= car_position[1] <= max_y