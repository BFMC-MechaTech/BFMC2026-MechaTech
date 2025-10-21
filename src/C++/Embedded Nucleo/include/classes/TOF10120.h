#ifndef TOF10120_h
#define TOF10120_h

#include <Arduino.h>
#include <Wire.h>
#include <config/Constants.h>

class TOF10120 {
public:
    TOF10120(TwoWire &wire = Wire, uint8_t address = 0x52);
    void readDistance(int8_t* dist);

private:
    uint8_t _addr;
    TwoWire &_wire;
};

#endif