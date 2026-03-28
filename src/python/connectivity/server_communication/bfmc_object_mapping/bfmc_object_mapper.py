import numpy as np

from connectivity.server_communication.bfmc_object_mapping.bfmc_object_id import BfmcObjectId


class BfmcObjectMapper:
    ZONES = {
        "ramp": ((5.94, 12.2), (5.94, 11.6), (1.37, 12.2), (1.37, 11.6)),
        "tunnel": ((1.97, 11.5), (1.97, 8.2), (5.3, 11.5), (5.3, 8.2)),
    }

    def __init__(self, control_base):
        self.__control_base = control_base

    def map_object_to_bfmc_object(self, obj) -> tuple[int, float, float]:
        if obj.name == "lucy":
            if self.__control_base.lane_tracker.getCrosswalkStatus():
                return BfmcObjectId.PEDESTRIAN_ON_CROSSWALK.id, obj.x, obj.y
            return BfmcObjectId.PEDESTRIAN_ON_ROAD.id, obj.x, obj.y
        if obj.name == "car" and self.__control_base.isParkingZone():
            return BfmcObjectId.STATIC_CAR_ON_PARKING.id, obj.x, obj.y

        car_position = self.__control_base.machine.getPosition()
        if self.__is_car_in_zone(car_position, self.ZONES.get("ramp")):
            return BfmcObjectId.RAMP.id, car_position[0], car_position[1]
        if self.__is_car_in_zone(car_position, self.ZONES.get("tunnel")):
            return BfmcObjectId.TUNNEL.id, car_position[0], car_position[1]
        bfmc_enum = BfmcObjectId.from_name(obj.name)
        if bfmc_enum is None:
            return None, None, None
        return bfmc_enum.id, obj.x, obj.y

    def __is_car_in_zone(self, car_position, zone):
        car_position_np = np.array(car_position)
        corners = [np.array(c) for c in zone]
        for i in range(4):
            corner = corners[i]
            next_corner = corners[(i + 1) % 4]
            edge = next_corner - corner
            from_corner_to_car = car_position_np - corner
            if np.cross(edge, from_corner_to_car) < 0:
                return False
        return True
