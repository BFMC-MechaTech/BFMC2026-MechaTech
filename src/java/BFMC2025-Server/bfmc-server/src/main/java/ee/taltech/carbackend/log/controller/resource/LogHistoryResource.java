package ee.taltech.carbackend.log.controller.resource;

import java.util.List;
import lombok.Value;

@Value
public class LogHistoryResource {

  List<LogResource> logs;
}
