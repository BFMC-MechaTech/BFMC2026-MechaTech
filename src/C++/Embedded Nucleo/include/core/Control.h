#ifndef Control_h
#define Control_h

#include <Arduino.h>

void adjustSteering(int8_t* err, int8_t* turn_ang);
void adjustSpeeding(int8_t* setpoint, int8_t* curr_speed);
void handleBeeper(int8_t* mode);
void processMode(int8_t* mode);

#endif