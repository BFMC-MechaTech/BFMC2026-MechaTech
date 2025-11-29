#ifndef Utils_h
#define Utils_h

#include <Arduino.h>

int8_t readSpeed();
uint8_t readBatteryLevel();
void readOrientation(int8_t* direction, int8_t* rel_angle);
void updateTransientSetpoint(bool manual, int8_t target, int8_t* current);
int16_t interpolateSpeed(int8_t speed_setpoint);

#endif