#ifndef Filter_h
#define Filter_h

#include <Arduino.h>

class Filter {
public:
    Filter(float filt_coef);
    Filter(int8_t noise_intensity, int8_t noise_thres);

    int8_t combinedFilter(int8_t new_val);
    void noiseCancellation(int8_t* new_val);

private:
    // Filtering
    int8_t _filt_val;
    int8_t _buffer[3];
    uint8_t _count = 0;
    bool _initial = true;

    // Noise cancellation
    bool _prev_sign = true;
    int8_t _prev_val;
    int16_t _noise_amp;
    uint32_t _zero_noise_count = 0;

    // Parameters
    float _filt_coef;
    int8_t _noise_intensity;
    int8_t _noise_thres;
    const float _noise_filt_coef = 0.15;
    const uint8_t _max_noise_pause = 5;
    const int8_t _ovf_val = 75;

    void initialize(int8_t initial_val);
    void updateNoiseAmplitude(int8_t new_val);
    int8_t median(int8_t new_val);
    int8_t expRunningAverage(int8_t new_val);
};

#endif