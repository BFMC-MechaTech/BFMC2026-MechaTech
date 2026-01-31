#include <config/Globals.h>

void readOrientation(int8_t* direction, int8_t* rel_angle) {
    sensors_event_t meas;
    imus.getEvent(&meas);
    int16_t angle = (int16_t) round(meas.orientation.x) % 360;
    switch (angle) {
        case 46 ... 135: *direction = EAST; *rel_angle = angle - 90; break;
        case 136 ... 225: *direction = SOUTH; *rel_angle = angle - 180; break;
        case 226 ... 315: *direction = WEST; *rel_angle = angle - 270; break;
        default:
            *rel_angle = (angle > 180) ? angle - 360 : angle;
            *direction = NORTH; break;
    }
}

int8_t readSpeed() {
    int16_t calc_speed = -round((float) enc.getAngularSpeed() * SPEED_CONV_COEF);
    return constrain(calc_speed, -CAR_MAX_SPEED, CAR_MAX_SPEED);
}

uint8_t readBatteryLevel() {
    float bat_volt = (float) analogRead(VBAT) / 4095 * VOLT_CONV_COEF;
    if (bat_volt >= voltage_map[0][0]) {
        return 100;
    } else if (bat_volt <= voltage_map[VOLT_POINTS - 1][0]) {
        return 0;
    }
    for (int8_t i = 0; i < VOLT_POINTS - 1; i++) {
        if (bat_volt <= voltage_map[i][0] && bat_volt > voltage_map[i + 1][0]) {
            float v1 = voltage_map[i][0], p1 = voltage_map[i][1];
            float v2 = voltage_map[i + 1][0], p2 = voltage_map[i + 1][1];
            return round(p1 + (bat_volt - v1) * (p2 - p1) / (v2 - v1));
        }
    }
    return 0;
}

int16_t interpolateSpeed(int8_t speed_setpoint) {
    if (speed_setpoint <= speeds_map[0][1]) {
        return speeds_map[0][0];
    } else if (speed_setpoint >= speeds_map[SP_POINTS - 1][1]) {
        return speeds_map[SP_POINTS - 1][0];
    }
    for (int8_t i = 0; i < SP_POINTS - 1; i++) {
        if (speed_setpoint >= speeds_map[i][1] && speed_setpoint < speeds_map[i + 1][1]) {
            int16_t s1 = speeds_map[i][1], v1 = speeds_map[i][0];
            int16_t s2 = speeds_map[i + 1][1], v2 = speeds_map[i + 1][0];
            return v1 + (speed_setpoint - s1) * (v2 - v1) / (s2 - s1);
        }
    }
    return 0;
}

void updateTransientSetpoint(bool manual, int8_t target_setpoint, float* current_setpoint) {
    if (target_setpoint == 0) {
        *current_setpoint = 0;
        return;
    }
    bool sign_changed = ((*current_setpoint > 0) != (target_setpoint > 0));
    if ((*current_setpoint == 0) || manual || sign_changed) {
        *current_setpoint = target_setpoint;
        return;
    }

    float diff = (float) target_setpoint - *current_setpoint;
    if (fabs(diff) <= SPEED_RAMP_RATE) {
        *current_setpoint = target_setpoint;
    } else {
        *current_setpoint += (diff > 0) ? SPEED_RAMP_RATE : -SPEED_RAMP_RATE;
    }
}