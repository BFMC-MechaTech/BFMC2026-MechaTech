package ee.taltech.carbackend.log.service;

import static java.lang.String.format;
import static java.time.format.DateTimeFormatter.ofPattern;

import ee.taltech.carbackend.log.controller.resource.LogResource;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.CopyOnWriteArrayList;
import lombok.Getter;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Getter
@Service
@RequiredArgsConstructor
public class LogService {

  private final List<LogResource> logs = new CopyOnWriteArrayList<>();

  public void addLog(LogResource record) {
    logs.add(record);
  }

  public void clear() {
    logs.clear();
  }

  public byte[] prepareLogsTextFile() {
    StringBuilder logData = new StringBuilder();

    for (LogResource log : getLogs()) {
      String timestamp = formatTimestamp(log.getTimestamp());
      String level = log.getLevel().name();
      String threadName = log.getThreadName();
      List<String> fullStackPath = log.getFullStackPath();
      String message = log.getMessage();

      logData.append(format("%s : %s : [%s] : %s%n", timestamp, level, threadName, message));
      fullStackPath.forEach(stackEntry -> logData.append(format("%s%n", stackEntry)));
    }

    return logData.toString().getBytes(StandardCharsets.UTF_8);
  }

  private String formatTimestamp(Instant timestamp) {
    DateTimeFormatter formatter = ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSSSSS'Z'")
        .withZone(ZoneOffset.UTC);
    return formatter.format(timestamp);
  }
}
