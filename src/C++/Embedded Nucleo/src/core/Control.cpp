#include <config/Globals.h>

void adjustSteering(int8_t err, int8_t* turn_ang) {
    float rel_x = (float) steering.compute(err, millis()) / DIVIDER;
    int8_t servo_deg = round(degrees((float(rel_x + (pow(rel_x, 3) / 5)))));
    *turn_ang = round(degrees(rel_x) * TURN_CONV_COEF);
    servo.write(servo_deg + SERVO_CENTER);
}

void adjustSpeeding(int8_t setpoint, int8_t curr_speed) {
    if (setpoint == 0) {
        esc.writeMicroseconds(ESC_CENTER);
        speeding.reset();
    } else {
        int8_t err = curr_speed - setpoint;
        int16_t pid_corr = speeding.compute(err, millis());
        int16_t approx_corr = interpolateSpeed(setpoint);
        esc.writeMicroseconds(approx_corr + pid_corr + ESC_CENTER);
    }
}

void handleBeeper(int8_t mode) {
    switch(mode) {
        case IDLE: break;
        case OFF:
            if (beeping_task != NULL) {
                vTaskDelete(beeping_task);
                beeping_task = NULL;
                noTone(BEEPER);
            }
            break;
        case SHORT:
        case LONG:
            if (beeping_task == NULL) {
                xTaskCreate(beep, "Beeping", 128, (void*)(intptr_t)mode, 1, &beeping_task);
            }
            break;
    }
}

void processMode(int8_t mode) {
    static int8_t prev_mode = LANE_PID;
    if (mode == prev_mode) return;
    switch(mode) {
        case MANUAL:
            manual = true;
        case LINEAR:
            kp_steer = 1;
            ki_steer = kd_steer = 0;
            break;
        case LANE_PID:
            manual = false;
            kp_steer = KP_LANE;
            ki_steer = KI_LANE;
            kd_steer = KD_LANE;
            steering.reset();
            break;
        case HEADING_PID:
            manual = false;
            kp_steer = KP_HEADING;
            ki_steer = KI_HEADING;
            kd_steer = KD_HEADING;
            steering.reset();
            break;
        case RESET_PID:
            steering.reset();
            return;
    }
    prev_mode = mode;
}