#include <classes/TOF10120.h>

TOF10120::TOF10120(TwoWire &wire, uint8_t address)
    : _wire(wire), _addr(address) {}

void TOF10120::readDistance(int8_t* dist_cm) {
    _wire.beginTransmission(_addr);
    _wire.write(0x00);
    if (_wire.endTransmission() != 0)
        return;

    uint32_t start_time = millis();
    while (!_wire.requestFrom(_addr, (uint8_t)2)) {
        if (millis() - start_time > 5)
            return;
    }

    if (_wire.available() >= 2) {
        uint16_t dist_mm = (_wire.read() << 8) | _wire.read();
        *dist_cm = (dist_mm <= TOM_MAX_DIST_MM) ? round((float) dist_mm * 0.1) : TOF_MAX_DIST;
    }
}