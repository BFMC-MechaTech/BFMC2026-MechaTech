package ee.taltech.carbackend.sensor.controller.resource;

import lombok.Value;

@Value
public class SensorResource {

  float value;
  String sensorName;
}