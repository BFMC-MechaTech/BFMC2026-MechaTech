#include <config/Globals.h>

void beep(void* beeping_mode) {
    int8_t mode = (int8_t)(intptr_t)beeping_mode;
    uint16_t duration = (mode == LONG) ? LONG_BEEP : SHORT_BEEP;

    tone(BEEPER, BEEP_FREQ);
    vTaskDelay(pdMS_TO_TICKS(duration));
    noTone(BEEPER);

    beeping_task = NULL;
    vTaskDelete(NULL);
}

void updateDistances(void*) {
    uint8_t dist_arr_len = sizeof(tofs) / sizeof(tofs[0]);
    int8_t distances[dist_arr_len];
    memset(distances, -1, dist_arr_len);
    for (;;) {
        for (uint8_t i = 0; i < dist_arr_len; i++) {
            tofs[i]->readDistance(&distances[i]);
            tof_filters[i]->noiseCancellation(&distances[i]);
        }
        if (xSemaphoreTake(readings_lock, portMAX_DELAY)) {
            for (uint8_t i = 0; i < dist_arr_len; i++) {
                readings[i + FRONT_LEFT_DIST] = distances[i]; 
            }
            xSemaphoreGive(readings_lock);
        }
        vTaskDelay(pdMS_TO_TICKS(DIST_UPD_PER));
    }
}

void updateOrientation(void*) {
    for (;;) {
        int8_t direction, rel_angle;
        readOrientation(&direction, &rel_angle);
        if (xSemaphoreTake(readings_lock, portMAX_DELAY)) {
            readings[DIRECTION] = direction;
            readings[ORIENTATION_ANGLE] = rel_angle;
            xSemaphoreGive(readings_lock);
        }
        vTaskDelay(pdMS_TO_TICKS(ORIENT_UPD_PER));
    }
}

void updateSpeeding(void*) {
    float transient_setpoint;
    for (;;) {
        int8_t setpoint = 0, speed = readSpeed();
        if (xSemaphoreTake(setpoint_lock, portMAX_DELAY)) {
            setpoint = speed_target_setpoint;
            xSemaphoreGive(setpoint_lock);
        }
        updateTransientSetpoint(manual, setpoint, &transient_setpoint);
        adjustSpeeding((int8_t)round(transient_setpoint), speed);
        if (xSemaphoreTake(readings_lock, portMAX_DELAY)) {
            speed = (abs(speed) < CAR_MIN_SPEED) ? 0 : speed;
            readings[SPEED] = speed_filter.combinedFilter(speed);
            xSemaphoreGive(readings_lock);
        }
        vTaskDelay(pdMS_TO_TICKS(SPEED_UPD_PER));
    }
}

void updateBatteryLevel(void*) {
    for (;;) {
        uint8_t level = readBatteryLevel();
        if (xSemaphoreTake(readings_lock, portMAX_DELAY)) {
            readings[BATTERY_LEVEL] = bat_filter.combinedFilter(level);
            xSemaphoreGive(readings_lock);
        }
        vTaskDelay(pdMS_TO_TICKS(BAT_LEVEL_UPD_PER));
    }
}

void updateTurningAngle(int8_t* turn_ang) {
    if (xSemaphoreTake(readings_lock, portMAX_DELAY)) {
        readings[TURNING_ANGLE] = *turn_ang;
        xSemaphoreGive(readings_lock);
    }
}

void broadcastReadings(void*) {
    TickType_t last_wakeup = xTaskGetTickCount();
    for (;;) {
        if (xSemaphoreTake(readings_lock, portMAX_DELAY)) {
            uint8_t checksum = 0;
            for (uint8_t i = 0; i < sizeof(readings); i++) {
                Serial.print(readings[i]);
                if (i < sizeof(readings) - 1) Serial.print(",");
                checksum ^= (uint8_t)readings[i];
            }
            Serial.print(","); Serial.print(checksum);
            Serial.println(";");
            xSemaphoreGive(readings_lock);
        }
        vTaskDelayUntil(&last_wakeup, pdMS_TO_TICKS(BROADCAST_PER));
    }
}

void serialReceiver(void*) {
    for (;;) {
        if (Serial.available()) {
            char str[20];
            uint8_t amount = Serial.readBytesUntil(';', str, sizeof(str) - 1);
            str[amount] = '\0';
            if (strcmp(str, "reset") == 0) {
                NVIC_SystemReset();
            }

            int8_t data[COMMAND_PACK_LEN];
            uint8_t count = 0;
            char* offset = strtok(str, ",");
            while (offset != NULL && count < COMMAND_PACK_LEN) {
                data[count++] = atoi(offset);
                offset = strtok(NULL, ",");
            }
            xQueueSend(command_queue, &data, portMAX_DELAY);
        }
        vTaskDelay(pdMS_TO_TICKS(SERIAL_POLL_PER));
    }
}

void commandHandler(void*) {
    int8_t command[COMMAND_PACK_LEN];
    int8_t turn_ang;
    for (;;) {
        if (xQueueReceive(command_queue, &command, portMAX_DELAY)) {
            processMode(command[CONTROL_MODE]);
            handleBeeper(command[BEEPER_STATE]);
            adjustSteering(command[STEERING_ERROR], &turn_ang);
            updateTurningAngle(&turn_ang);
            if (xSemaphoreTake(setpoint_lock, portMAX_DELAY)) {
                speed_target_setpoint = command[SPEED_SETPOINT];
                xSemaphoreGive(setpoint_lock);
            }
        }
    }
}