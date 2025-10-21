package ee.taltech.carbackend.button.controller;

import ee.taltech.carbackend.button.controller.resource.ButtonResource;
import lombok.RequiredArgsConstructor;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@RequiredArgsConstructor
@MessageMapping("/buttons")
public class ButtonController {

  @MessageMapping("/create")
  @SendTo("/topic/buttons")
  public ButtonResource createButton(@RequestBody ButtonResource buttonResource) {
    return buttonResource;
  }
}
