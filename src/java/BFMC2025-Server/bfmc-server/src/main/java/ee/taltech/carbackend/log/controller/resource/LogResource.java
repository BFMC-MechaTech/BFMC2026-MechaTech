package ee.taltech.carbackend.log.controller.resource;

import ee.taltech.carbackend.log.enums.LogLevelType;
import java.time.Instant;
import java.util.List;
import lombok.Value;

@Value
public class LogResource {

  String message;
  List<String> fullStackPath;
  String threadName;
  LogLevelType level;
  Instant timestamp;
}