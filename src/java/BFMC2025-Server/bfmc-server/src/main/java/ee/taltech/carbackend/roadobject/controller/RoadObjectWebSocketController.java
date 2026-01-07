package ee.taltech.carbackend.roadobject.controller;

import ee.taltech.carbackend.roadobject.controller.resource.RoadObjectsResource;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@MessageMapping("/road-object")
public class RoadObjectWebSocketController {

  @MessageMapping("/create")
  @SendTo("/topic/road-object")
  public RoadObjectsResource createRoadObject(@RequestBody RoadObjectsResource roadObjectsResource) {
    return roadObjectsResource;
  }
}
