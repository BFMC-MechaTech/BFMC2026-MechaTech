from enum import Enum


class RoadObjectType(str, Enum):
    CROSSWALK_SIGN = "crosswalk"
    HIGHWAY_ENTRANCE_SIGN = "highway_entrance"
    HIGHWAY_EXIT_SIGN = "highway_exit"
    NO_ENTRY_ROAD_SIGN = "no-entry"
    ONE_WAY_ROAD_SIGN = "one-way"
    PARKING_SIGN = "parking"
    PRIORITY_SIGN = "priority"
    ROUNDABOUT_SIGN = "round-about"
    STOP_SIGN = "stop"
    LUCY = "lucy"
    CAR = "car"
