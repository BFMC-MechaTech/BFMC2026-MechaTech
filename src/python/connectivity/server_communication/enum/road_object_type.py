from enum import Enum


class RoadObjectType(str, Enum):
    CROSSWALK_SIGN = "crosswalk_sign"
    HIGHWAY_ENTRANCE_SIGN = "highway_entrance_sign"
    HIGHWAY_EXIT_SIGN = "highway_exit_sign"
    NO_ENTRY_ROAD_SIGN = "no_entry_road_sign"
    ONE_WAY_ROAD_SIGN = "one_way_road_sign"
    PARKING_SIGN = "parking_sign"
    PRIORITY_SIGN = "priority_sign"
    ROUNDABOUT_SIGN = "roundabout_sign"
    STOP_SIGN = "stop_sign"
    LUCY = "lucy"
    CAR = "car"
