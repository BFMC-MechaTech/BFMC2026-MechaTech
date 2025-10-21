#ifndef PIDcontroller_h
#define PIDcontroller_h

#include <Arduino.h>

class PID {
public:
    PID(float& kp, float& ki, float& kd, int16_t lower_limit, int16_t upper_limit);
    PID(const float* kp, const float* ki, const float* kd,
        int16_t lower_limit, int16_t upper_limit);

    int16_t compute(int8_t* err, uint32_t curr_millis);
    void reset();

private:
    float _integral;
    int16_t _last_err;
    uint32_t _last_calc;
    bool _initial = true;

    float* _kp;
    float* _ki;
    float* _kd;

    const int16_t _upper_lim;
    const int16_t _lower_lim;
};

#endif