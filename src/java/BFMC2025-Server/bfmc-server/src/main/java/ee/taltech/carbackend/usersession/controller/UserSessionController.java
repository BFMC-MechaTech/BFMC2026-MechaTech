package ee.taltech.carbackend.usersession.controller;

import static org.springframework.http.HttpStatus.OK;
import static org.springframework.http.ResponseEntity.ok;

import ee.taltech.carbackend.log.controller.resource.LogFilterResource;
import ee.taltech.carbackend.usersession.service.UserSessionService;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/user-session/{userSessionId}")
@RequiredArgsConstructor
public class UserSessionController {

  private final UserSessionService userSessionService;

  @GetMapping("/log-filters")
  public ResponseEntity<LogFilterResource> getLogFilter(@PathVariable("userSessionId") UUID sessionId) {
    LogFilterResource logFilterResource = new LogFilterResource(
        userSessionService
            .getUserSession(sessionId)
            .getLogLevels());
    return ok(logFilterResource);
  }

  @PatchMapping("/log-filters")
  @ResponseStatus(OK)
  public void changeLogFilters(@PathVariable("userSessionId") UUID sessionId, @RequestBody LogFilterResource logFilterResource) {
    userSessionService.updateLogFilters(logFilterResource.getLevels(), sessionId);
  }
}
