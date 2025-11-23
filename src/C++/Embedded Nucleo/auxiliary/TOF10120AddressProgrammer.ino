#include <Wire.h>
#include <SoftwareSerial.h>

#define RX_PIN  3
#define TX_PIN  2

SoftwareSerial tofSerial(RX_PIN, TX_PIN);

void setup() {
  Wire.begin();
  Serial.begin(9600);
  tofSerial.begin(9600);

  Serial.println("TOF10120 Address Programmer via UART");
  Serial.println("Enter new address. Expect that actual adress is quite random.");
}

void loop() {
  if (Serial.available()) {
    String input = Serial.readStringUntil('\n');
    input.trim();
    if (input.length() == 0) return;

    char *endptr;
    long hexAddr = strtol(input.c_str(), &endptr, 16);
    if (*endptr != '\0' || hexAddr < 0x08 || hexAddr > 0x77) {
      Serial.println("Invalid address! Enter HEX value between 08 and 77");
      return;
    }

    long decAddr = hexAddr;
    char cmdBuf[16];
    snprintf(cmdBuf, sizeof(cmdBuf), "s7-%03lu#", decAddr);

    Serial.print("Sending command to TOF: ");
    Serial.println(cmdBuf);

    tofSerial.write(cmdBuf);
    delay(100);

    Serial.println("Command sent. Use I2C scanner to confirm the actual address.");
    Serial.println("Power-cycle the sensor to apply the change.");
  }
}
