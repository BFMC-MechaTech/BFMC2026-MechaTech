package ee.taltech.carbackend.usersession.domain;

import ee.taltech.carbackend.log.enums.LogLevelType;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import lombok.Builder;
import lombok.Data;

@Data
@Builder
public class UserSession {

  private UUID id;
  private List<LogLevelType> logLevels;
}
