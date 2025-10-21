#include <classes/Filter.h>

Filter::Filter(const float* filt_coef)
    : _filt_coef(const_cast<float*>(filt_coef)) {}

Filter::Filter(const int8_t* noise_intensity, const int8_t* noise_thres)
    : _noise_intensity(const_cast<int8_t*>(noise_intensity)),
    _noise_thres(const_cast<int8_t*>(noise_thres)) {}

void Filter::setCancellationParams(float filt_coef, uint8_t max_noise_pause, int8_t overflow_val) {
    _noise_filt_coef = filt_coef;
    _max_noise_pause = max_noise_pause;
    _ovf_val = overflow_val;
}

int8_t Filter::combinedFilter(int8_t new_val) {
    if (_initial) initialize(new_val);
    return expRunningAverage(median(new_val));
}

void Filter::noiseCancellation(int8_t* new_val) {
    updateNoiseAmplitude(*new_val);
    *new_val = _noise_amp < *_noise_thres ? *new_val : _ovf_val;
}

void Filter::initialize(int8_t initial_val) {
    _filt_val = initial_val;
    memset(_buffer, initial_val, sizeof(_buffer));
    _initial = false;
}

void Filter::updateNoiseAmplitude(int8_t& new_val) {
    int16_t diff = new_val - _prev_val;
    if (((diff > 0 && !_prev_sign) || (diff < 0 && _prev_sign)) && abs(diff) >= *_noise_intensity) {
        _noise_amp += (abs(diff) - _noise_amp) * _noise_filt_coef;
        _prev_sign = !_prev_sign;
        _zero_noise_count = 0;
    } else if (_zero_noise_count > _max_noise_pause) {
        _noise_amp -= _noise_amp * _noise_filt_coef;
    }
    _zero_noise_count++;
    _prev_val = new_val;
}

int8_t Filter::median(int8_t new_val) {
    _buffer[_count] = new_val;
    if (++_count >= 3) _count = 0;
    if (max(_buffer[0], _buffer[1]) == max(_buffer[1], _buffer[2])) {
        return max(_buffer[0], _buffer[2]);
    } else {
        return max(_buffer[1], min(_buffer[0], _buffer[2]));
    }
}

int8_t Filter::expRunningAverage(int8_t new_val) {
    int8_t delta = round(float((new_val - _filt_val) * *_filt_coef));
    if (delta == 0 && new_val != _filt_val) {
        delta = (new_val > _filt_val) ? 1 : -1;
    }
    _filt_val += delta;
    return _filt_val;
}