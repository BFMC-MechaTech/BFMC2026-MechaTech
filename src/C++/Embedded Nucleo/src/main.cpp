#include <config/Globals.h>

float kp_steer = KP_LANE;
float ki_steer = KI_LANE;
float kd_steer = KD_LANE;

TwoWire I2C_front(SDA_FRONT, SCL_FRONT);
TwoWire I2C_rear(SDA_REAR, SCL_REAR);

TOF10120 tof_up(I2C_front, 0x19);
TOF10120 tof_front_left(I2C_front, 0x20);
TOF10120 tof_front_right(I2C_front, 0x21);
TOF10120 tof_right(I2C_rear, 0x22);
TOF10120 tof_left(I2C_rear, 0x23);
TOF10120 tof_rear(I2C_rear, 0x24);

Filter tof_up_filt(TOF_NOISE_INTENSITY, TOF_NOISE_THRES);
Filter tof_fleft_filt(TOF_NOISE_INTENSITY, TOF_NOISE_THRES);
Filter tof_fright_filt(TOF_NOISE_INTENSITY, TOF_NOISE_THRES);
Filter tof_right_filt(TOF_NOISE_INTENSITY, TOF_NOISE_THRES);
Filter tof_left_filt(TOF_NOISE_INTENSITY, TOF_NOISE_THRES);
Filter tof_rear_filt(TOF_NOISE_INTENSITY, TOF_NOISE_THRES);

Adafruit_BNO055 imus(55, 0x29, &I2C_rear);
AS5600 enc(&I2C_rear);

PID steering(kp_steer, ki_steer, kd_steer, -STEER_PID_RANGE, STEER_PID_RANGE);
PID speeding(&kp_spd, &ki_spd, &kd_spd, -SPEED_PID_RANGE, SPEED_PID_RANGE);

Filter speed_filter(SPEED_FILT_COEF);
Filter bat_filter(BAT_LVL_FILT_COEF);

Servo esc;
Servo servo;

int8_t readings[11];
int8_t speed_target_setpoint;
bool manual = false;
QueueHandle_t command_queue;
SemaphoreHandle_t readings_lock, setpoint_lock;
TaskHandle_t beeping_task = NULL;

TOF10120* tofs[] = {
    &tof_front_left, &tof_front_right,
    &tof_left, &tof_right,
    &tof_rear, &tof_up
};

Filter* tof_filters[] = {
    &tof_fleft_filt, &tof_fright_filt,
    &tof_left_filt, &tof_right_filt,
    &tof_rear_filt, &tof_up_filt
};


void setup() {
    communicationSetup();
    actuatorsSetup();
    sensorsSetup();

    readings_lock = xSemaphoreCreateMutex();
    setpoint_lock = xSemaphoreCreateMutex();
    command_queue = xQueueCreate(10, COMMAND_PACK_SIZE);

    xTaskCreate(serialReceiver, "Serial Receiver", 256, NULL, 4, NULL);
    xTaskCreate(commandHandler, "Command Handler", 256, NULL, 4, NULL);
    xTaskCreate(broadcastReadings, "Broadcast", 256, NULL, 3, NULL);

    xTaskCreate(updateDistances, "TOF sensors", 128, NULL, 3, NULL);
    xTaskCreate(updateOrientation, "IMU sensor", 128, NULL, 3, NULL);
    xTaskCreate(updateSpeeding, "Encoder and cruise control", 128, NULL, 3, NULL);
    xTaskCreate(updateBatteryLevel, "Battery level", 128, NULL, 1, NULL);

    vTaskStartScheduler();
}

void loop() {}