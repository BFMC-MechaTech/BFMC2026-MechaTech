#include <classes/PIDcontroller.h>

PID::PID(float& kp_ref, float& ki_ref, float& kd_ref, int16_t low_lim, int16_t up_lim)
    : _kp(&kp_ref), _ki(&ki_ref), _kd(&kd_ref), _lower_lim(low_lim), _upper_lim(up_lim) {}

PID::PID(const float* kp_ptr, const float* ki_ptr, const float* kd_ptr,
         int16_t low_lim, int16_t up_lim)
    : _kp(const_cast<float*>(kp_ptr)),
      _ki(const_cast<float*>(ki_ptr)),
      _kd(const_cast<float*>(kd_ptr)),
      _lower_lim(low_lim), _upper_lim(up_lim) {}

int16_t PID::compute(int8_t* err, uint32_t curr_millis) {
    int8_t output;

    if (!_initial) {
        float dt = (float)(curr_millis - _last_calc) / 1000;
        _integral += (float)(*err + _last_err) * dt / 2;
        _integral = constrain(_integral, _lower_lim, _upper_lim);
        float derivative = (float)(*err - _last_err) / dt;
        output = round((float)(*_kp * *err) + (*_ki * _integral) + (*_kd * derivative));
    } else {
        _initial = false;
        output = round((float)*_kp * *err);
    }

    _last_calc = curr_millis;
    _last_err = *err;
    return constrain(output, _lower_lim, _upper_lim);
}

void PID::reset() {
    _integral = 0;
    _initial = true;
}