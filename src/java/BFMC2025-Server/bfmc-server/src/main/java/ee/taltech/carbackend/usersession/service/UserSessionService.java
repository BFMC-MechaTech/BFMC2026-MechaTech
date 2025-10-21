package ee.taltech.carbackend.usersession.service;

import ee.taltech.carbackend.log.enums.LogLevelType;
import ee.taltech.carbackend.usersession.domain.UserSession;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import lombok.Getter;
import lombok.SneakyThrows;
import org.springframework.data.crossstore.ChangeSetPersister.NotFoundException;
import org.springframework.stereotype.Service;

@Getter
@Service
public class UserSessionService {

  private final List<UserSession> userSessions = new CopyOnWriteArrayList<>();

  public void addUserSession(UserSession userSession) {
    userSessions.add(userSession);
  }

  @SneakyThrows
  public UserSession getUserSession(UUID id) {
    return userSessions.stream()
        .filter(userSession -> userSession.getId().equals(id))
        .findFirst()
        .orElseThrow(NotFoundException::new);
  }

  public void deleteSession(UUID sessionId) {
    userSessions.removeIf(userSession -> !userSession.getId().equals(sessionId));
  }

  public void updateLogFilters(List<LogLevelType> logLevels, UUID sessionId) {
    userSessions.stream()
        .filter(userSession -> userSession.getId().equals(sessionId))
        .forEach(userSession -> userSession.setLogLevels(logLevels));
  }
}
