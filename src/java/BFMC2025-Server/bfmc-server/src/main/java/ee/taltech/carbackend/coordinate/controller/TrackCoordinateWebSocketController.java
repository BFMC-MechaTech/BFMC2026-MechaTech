package ee.taltech.carbackend.coordinate.controller;

import ee.taltech.carbackend.coordinate.controller.resource.CoordinateResource;
import ee.taltech.carbackend.coordinate.controller.resource.CoordinatesResource;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;
import java.util.List;

@Controller
@MessageMapping("/track/coordinates")
public class TrackCoordinateWebSocketController {

  @MessageMapping("/create")
  @SendTo("/topic/track/coordinates")
  public CoordinatesResource createTrackCoordinates(@RequestBody CoordinatesResource coordinatesResource) {
    return coordinatesResource;
  }
}


