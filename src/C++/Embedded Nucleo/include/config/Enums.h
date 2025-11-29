#ifndef Enums_h
#define Enums_h

enum control_modes {
    MANUAL,
    LINEAR,
    LANE_PID,
    HEADING_PID,
    RESET_PID
};

enum beeping_modes {
    IDLE,
    OFF,
    SHORT,
    LONG
};

enum directions {
    NORTH, EAST, SOUTH, WEST
};

enum readings_metrics {
    TURNING_ANGLE,
    SPEED,
    ORIENTATION_ANGLE,
    DIRECTION,
    BATTERY_LEVEL,
    FRONT_LEFT_DIST, FRONT_RIGHT_DIST,
    LEFT_DIST, RIGHT_DIST,
    REAR_DIST, UPPER_DIST
};

enum command_metrics {
    STEERING_ERROR,
    SPEED_SETPOINT,
    CONTROL_MODE,
    BEEPER_STATE
};

#endif