package ee.taltech.carbackend.log.controller;

import static io.jsonwebtoken.Header.CONTENT_TYPE;
import static org.springframework.http.HttpHeaders.CONTENT_DISPOSITION;
import static org.springframework.http.HttpStatus.OK;
import static org.springframework.http.MediaType.APPLICATION_OCTET_STREAM_VALUE;
import static org.springframework.http.ResponseEntity.ok;

import ee.taltech.carbackend.log.controller.resource.LogHistoryResource;
import ee.taltech.carbackend.log.controller.resource.LogResource;
import ee.taltech.carbackend.log.enums.LogLevelType;
import ee.taltech.carbackend.log.service.LogService;
import ee.taltech.carbackend.usersession.service.UserSessionService;
import java.util.List;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/logs")
@RequiredArgsConstructor
public class LogController {

  private final UserSessionService userSessionService;
  private final LogService logService;

  @GetMapping("/history")
  public ResponseEntity<LogHistoryResource> getLogHistory(@RequestParam UUID sessionId) {
    List<LogLevelType> userLogLevels = userSessionService
        .getUserSession(sessionId)
        .getLogLevels();
    List<LogResource> logs = logService
        .getLogs()
        .stream()
        .filter(logResource -> userLogLevels.contains(logResource.getLevel()))
        .toList();
    return ok(new LogHistoryResource(logs));
  }

  @GetMapping("/history/save")
  public ResponseEntity<byte[]> getLogForDownload() {
    byte[] logBytes = logService.prepareLogsTextFile();

    HttpHeaders headers = new HttpHeaders();
    headers.add(CONTENT_DISPOSITION, "attachment; filename=data.txt");
    headers.add(CONTENT_TYPE, APPLICATION_OCTET_STREAM_VALUE);

    return new ResponseEntity<>(logBytes, headers, OK);
  }
}
