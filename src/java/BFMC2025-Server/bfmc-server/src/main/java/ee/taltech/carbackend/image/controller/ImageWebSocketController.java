package ee.taltech.carbackend.image.controller;

import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@MessageMapping("/images")
public class ImageWebSocketController {

  @MessageMapping("/create")
  @SendTo("/topic/images")
  public byte[] uploadImage(@RequestBody byte[] payload) {
    return payload;
  }
}
