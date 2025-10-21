#ifndef Tasks_h
#define Tasks_h

#include <Arduino.h>

void beep(void* beeping_mode);
void serialReceiver(void*);
void commandHandler(void*);
void broadcastReadings(void*);
void updateDistances(void*);
void updateOrientation(void*);
void updateSpeeding(void*);
void updateBatteryLevel(void*);
void updateTurningAngle(int8_t* turn_ang);

#endif