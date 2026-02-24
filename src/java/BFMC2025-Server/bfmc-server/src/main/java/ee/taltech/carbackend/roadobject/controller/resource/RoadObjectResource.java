package ee.taltech.carbackend.roadobject.controller.resource;

import lombok.Value;

@Value
public class RoadObjectResource {
  int id;
  String name;
  float x;
  float y;
  float heading;
  String trafficLightState;
}
