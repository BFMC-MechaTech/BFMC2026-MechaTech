from enum import Enum

class BfmcObjectId(Enum):
    STOP_SIGN = 1
    PRIORITY_SIGN = 2
    PARKING_SIGN = 3
    CROSSWALK_SIGN = 4
    HIGHWAY_ENTRANCE_SIGN = 5
    HIGHWAY_EXIT_SIGN = 6
    ROUNDABOUT_SIGN = 7
    ONE_WAY_ROAD_SIGN = 8
    NO_ENTRY_ROAD_SIGN = 9
    STATIC_CAR_ON_PARKING = 10
    PEDESTRIAN_ON_CROSSWALK = 11
    PEDESTRIAN_ON_ROAD = 12
    ROADBLOCK = 13
    TRAFFIC_LIGHT = 14
    FOG = 15
    TUNNEL = 16
    RAMP = 17

    @property
    def id(self) -> int:
        return self.value

    @classmethod
    def from_name(cls, name):
        aliases = {
            "stop": cls.STOP_SIGN,
            "priority": cls.PRIORITY_SIGN,
            "parking": cls.PARKING_SIGN,
            "crosswalk": cls.CROSSWALK_SIGN,
            "highway_entrance": cls.HIGHWAY_ENTRANCE_SIGN,
            "highway_exit": cls.HIGHWAY_EXIT_SIGN,
            "round-about": cls.ROUNDABOUT_SIGN,
            "one-way": cls.ONE_WAY_ROAD_SIGN,
            "no-entry": cls.NO_ENTRY_ROAD_SIGN,
            "light": cls.TRAFFIC_LIGHT,
        }
        return aliases.get(name)
