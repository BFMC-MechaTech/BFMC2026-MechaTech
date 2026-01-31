#ifndef Constants_h
#define Constants_h

// ==================== SETTINGS ====================
#define SERVO_CENTER 90
#define SERVO_SIDE_RANGE 50
#define STEER_PID_RANGE 100

#define ESC_CENTER 1500
#define SPEED_PID_RANGE 150

#define BEEP_FREQ 2800
#define LONG_BEEP 1250
#define SHORT_BEEP 500

#define TOF_MAX_DIST 75
#define CAR_MAX_SPEED 80
#define CAR_MIN_SPEED 5

#define TURN_CONV_COEF 0.68
#define SPEED_CONV_COEF 0.0185
#define VOLT_CONV_COEF 14.38

#define BAT_LVL_FILT_COEF 0.25
#define SPEED_FILT_COEF 0.15
#define TOF_NOISE_THRES 5
#define TOF_NOISE_INTENSITY 5

#define COMMAND_PACK_LEN 4
#define SERIAL_POLL_PER 5
#define BROADCAST_PER 25
#define SPEED_UPD_PER 25
#define ORIENT_UPD_PER 50
#define DIST_UPD_PER 75
#define BAT_LEVEL_UPD_PER 5000

#define SPEED_RAMP_RATE_PER_S 15

#define KP_LANE 0.95
#define KI_LANE 0.35
#define KD_LANE 0.12

#define KP_HEADING 0.9
#define KI_HEADING 0.15
#define KD_HEADING 0.2

const float kp_spd = 0.75;
const float ki_spd = 0.85;
const float kd_spd = 0.015;

#define VOLT_POINTS 21
const float voltage_map[VOLT_POINTS][2] = {
  {8.4, 100}, {8.1, 95}, {7.94, 90}, {7.82, 85}, {7.74, 80},
  {7.66, 75}, {7.59, 70}, {7.52, 65}, {7.47, 60}, {7.42, 55},
  {7.39, 50}, {7.36, 45}, {7.32, 40}, {7.3, 35}, {7.27, 30},
  {7.22, 25}, {7.16, 20}, {7.04, 15}, {6.88, 10}, {6.56, 5},
  {6.0, 0}
};

#define SP_POINTS 16
const int16_t speeds_map[SP_POINTS][2] = {
  {224, -80}, {213, -70}, {201, -60}, {189, -50},
  {174, -40}, {159, -30}, {143, -20}, {122, -10},
  {-80, 10}, {-99, 20}, {-117, 30}, {-131, 40},
  {-141, 50}, {-152, 60}, {-163, 70}, {-174, 80}
};

// ================ DERIVED CONSTANTS ===============
#define SERVO_MIN (SERVO_CENTER - SERVO_SIDE_RANGE)
#define SERVO_MAX (SERVO_CENTER + SERVO_SIDE_RANGE)
#define DIVIDER ceil((float) STEER_PID_RANGE / sin(radians(SERVO_SIDE_RANGE)))
#define TOM_MAX_DIST_MM TOF_MAX_DIST * 10
#define SPEED_RAMP_RATE (float) SPEED_RAMP_RATE_PER_S * SPEED_UPD_PER / 1000

#define COMMAND_PACK_SIZE sizeof(int8_t) * COMMAND_PACK_LEN

// ===================== IO PINS ====================
#define SERVO_PIN PB13
#define ESC_PIN PA15
#define BEEPER PC7

#define SDA_FRONT PB9
#define SCL_FRONT PB8

#define SDA_REAR PB3
#define SCL_REAR PB10

#define VBAT PC0
#define ICONS PC1
#define IMU_POW PA8

#endif