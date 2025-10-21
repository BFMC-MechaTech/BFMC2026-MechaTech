package ee.taltech.carbackend.coordinate.controller;

import ee.taltech.carbackend.coordinate.controller.resource.CoordinateResource;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@MessageMapping("/coordinates")
public class CoordinateWebSocketController {

  @MessageMapping("/create")
  @SendTo("/topic/coordinates")
  public CoordinateResource createCoordinate(@RequestBody CoordinateResource coordinateResource) {
//    System.out.println(coordinateResource);
    return coordinateResource;
  }
}
