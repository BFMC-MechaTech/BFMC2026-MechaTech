package ee.taltech.carbackend.sensor.controller;

import ee.taltech.carbackend.sensor.controller.resource.SensorResource;
import lombok.RequiredArgsConstructor;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@RequiredArgsConstructor
@MessageMapping("/sensors")
public class SensorWebSocketController {

  @MessageMapping("/create")
  @SendTo("/topic/sensors")
  public SensorResource createSensor(@RequestBody SensorResource sensorResource) {
//    System.out.println(sensorResource);
    return sensorResource;
  }
}
