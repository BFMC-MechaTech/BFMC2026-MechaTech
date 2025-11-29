# Serial Communication Protocol

## Command package format

- **Index 0:** `[-100, 100]` - Raw steering error
  
- **Index 1:** `[-60, 60]` - Speed setpoint, _cm/s_

- **Index 2:** `[0, 3]` - Steering control mode / Action
    `0, MANUAL`-  Manual steering and direct speed control

    `1, LINEAR`-  Linear steering control

    `2, LANE_PID` - External error based PID (optimized for LaneTracking.py)

    `3, HEADING_PID` - External error based PID (optimized for KinematicModel.py heading)

    `4, RESET_PID` - PID reset

- **Index 3:** `[0, 3]` - Beeper

    `0, IDLE` - Beeper pending

    `1, OFF` - Turn beeper off

    `2, SHORT` - Initiate short beep

    `3, LONG` - Initiate long beep


## Readings package format

- **Index 0:** `[-30, 30]` - Actual turning angle, _degrees_

- **Index 1:** `[-80, 80]` - Measured speed, _cm/s_

- **Index 2:** `[-45, 45]` - Angle in relation to current direction, _degrees_

- **Index 3:** `[0, 3]` - Current direction

- **Index 4:** `[0, 100]` - Battery level, _%_

- **Index 5:** `[0, 75]` - Front left distance, _cm_

- **Index 6:** `[0, 75]` - Front right distance, _cm_

- **Index 7:** `[0, 75]` - Left distance, _cm_

- **Index 8:** `[0, 75]` - Right distance, _cm_

- **Index 9:** `[0, 75]` - Rear distance, _cm_

- **Index 10:** `[0, 75]` - Upper distance, _cm_