package ee.taltech.carbackend.log.controller;

import ee.taltech.carbackend.log.controller.resource.LogResource;
import ee.taltech.carbackend.log.service.LogService;
import ee.taltech.carbackend.usersession.service.UserSessionService;
import lombok.RequiredArgsConstructor;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.RequestBody;

@Controller
@RequiredArgsConstructor
@MessageMapping("/logs")
public class LogWebSocketController {

  private final UserSessionService userSessionService;
  private final LogService logService;
  private final SimpMessagingTemplate messagingTemplate;

  @MessageMapping("/create")
  public void createLog(@RequestBody LogResource logResource) {
    logService.addLog(logResource);
    userSessionService.getUserSessions()
        .stream()
        .filter(userSession -> userSession.getLogLevels().contains(logResource.getLevel()))
        .forEach(userSession -> messagingTemplate
            .convertAndSendToUser(userSession.getId().toString(), "/topic/logs", logResource));
  }
}
