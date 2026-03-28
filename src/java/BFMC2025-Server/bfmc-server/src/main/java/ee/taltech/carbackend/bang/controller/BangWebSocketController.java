package ee.taltech.carbackend.bang.controller;

import ee.taltech.carbackend.bang.controller.resource.BangMessageResource;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@MessageMapping("/bang-messages")
public class BangWebSocketController {

  @MessageMapping("/create")
  @SendTo("/topic/bang-messages")
  public BangMessageResource createBangMessage(@RequestBody BangMessageResource bangMessageResource) {
    return bangMessageResource;
  }
}
