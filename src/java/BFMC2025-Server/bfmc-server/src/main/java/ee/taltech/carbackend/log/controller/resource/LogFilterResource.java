package ee.taltech.carbackend.log.controller.resource;

import ee.taltech.carbackend.log.enums.LogLevelType;
import java.util.List;
import lombok.Value;

@Value
public class LogFilterResource {

  List<LogLevelType> levels;
}
