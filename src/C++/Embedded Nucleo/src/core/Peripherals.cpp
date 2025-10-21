#include <config/Globals.h>

void communicationSetup() {
    Serial.begin(460800);
    Serial.setTimeout(10);
    I2C_front.begin();
    I2C_rear.begin();
    I2C_front.setClock(400000);
    I2C_rear.setClock(400000);
}

void actuatorsSetup() {
    esc.attach(ESC_PIN);
    servo.attach(SERVO_PIN);
    servo.write(SERVO_CENTER);
    esc.writeMicroseconds(ESC_CENTER);
    pinMode(BEEPER, OUTPUT);
}

void sensorsSetup() {
    analogReadResolution(12);
    pinMode(IMU_POW, OUTPUT);
    digitalWrite(IMU_POW, LOW); delay(150);
    digitalWrite(IMU_POW, HIGH); delay(650);
    imus.begin();
    enc.begin();
    delay(25);
}