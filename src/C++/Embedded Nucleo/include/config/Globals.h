#ifndef Globals_h
#define Globals_h

#include <Arduino.h>
#include <STM32FreeRTOS.h>
#include <HardwareSerial.h>
#include <Wire.h>

#include <Servo.h>
#include <Adafruit_BNO055.h>
#include <AS5600.h>

#include <config/Constants.h>
#include <config/Enums.h>
#include <classes/PIDcontroller.h>
#include <classes/Filter.h>
#include <classes/TOF10120.h>
#include <core/Control.h>
#include <core/Utils.h>
#include <core/Peripherals.h>
#include <core/Tasks.h>

extern TwoWire I2C_front;
extern TwoWire I2C_rear;

extern TOF10120 tof_front_left;
extern TOF10120 tof_front_right;
extern TOF10120 tof_left;
extern TOF10120 tof_right;
extern TOF10120 tof_rear;

extern Filter tof_fleft_filt;
extern Filter tof_fright_filt;
extern Filter tof_left_filt;
extern Filter tof_right_filt;
extern Filter tof_rear_filt;

extern Adafruit_BNO055 imus;
extern AS5600 enc;

extern PID steering;
extern PID speeding;

extern Filter speed_filter;
extern Filter bat_filter;

extern Servo esc;
extern Servo servo;

extern float kp_steer, ki_steer, kd_steer;
extern int8_t readings[11];
extern int8_t speed_target_setpoint;
extern bool manual;

extern QueueHandle_t command_queue;
extern SemaphoreHandle_t readings_lock, setpoint_lock;
extern TaskHandle_t beeping_task;

extern TOF10120* tofs[6];
extern Filter* tof_filters[6];

#endif