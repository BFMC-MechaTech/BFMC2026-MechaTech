package ee.taltech.carbackend.config;

import static ee.taltech.carbackend.log.enums.LogLevelType.DEBUG;
import static ee.taltech.carbackend.log.enums.LogLevelType.ERROR;
import static ee.taltech.carbackend.log.enums.LogLevelType.INFO;
import static ee.taltech.carbackend.log.enums.LogLevelType.WARN;
import static java.util.UUID.fromString;

import ee.taltech.carbackend.carsession.service.CarSessionService;
import ee.taltech.carbackend.log.service.LogService;
import ee.taltech.carbackend.usersession.domain.UserSession;
import ee.taltech.carbackend.usersession.service.UserSessionService;
import java.util.List;
import java.util.Objects;
import lombok.NonNull;
import lombok.RequiredArgsConstructor;
import org.springframework.messaging.Message;
import org.springframework.messaging.MessageChannel;
import org.springframework.messaging.MessageHeaders;
import org.springframework.messaging.simp.SimpMessageType;
import org.springframework.messaging.simp.stomp.StompHeaderAccessor;
import org.springframework.messaging.support.ChannelInterceptor;
import org.springframework.stereotype.Component;
import org.springframework.util.MultiValueMap;

@Component
@RequiredArgsConstructor
public class SessionChannelInterceptor implements ChannelInterceptor {

  private final UserSessionService userSessionService;
  private final CarSessionService carSessionService;
  private final LogService logService;

  @Override
  public Message<?> preSend(@NonNull Message<?> message, @NonNull MessageChannel channel) {
    MessageHeaders headers = message.getHeaders();
    MultiValueMap<String, String> multiValueMap = headers.get(
        StompHeaderAccessor.NATIVE_HEADERS,
        MultiValueMap.class
    );

    if (multiValueMap == null) {
      return message;
    }

    if (headers.get(StompHeaderAccessor.MESSAGE_TYPE_HEADER, SimpMessageType.class) == SimpMessageType.CONNECT
        && Objects.equals(multiValueMap.getFirst("role"), "car")) {
      logService.clear();
      carSessionService.createCarSession();
    } else if (headers.get(StompHeaderAccessor.MESSAGE_TYPE_HEADER, SimpMessageType.class) == SimpMessageType.DISCONNECT
        && Objects.equals(multiValueMap.getFirst("role"), "car")) {
      carSessionService.deleteCarSession();
    } else if (headers.get(StompHeaderAccessor.MESSAGE_TYPE_HEADER, SimpMessageType.class) == SimpMessageType.CONNECT
        && Objects.equals(multiValueMap.getFirst("role"), "user")) {
      UserSession userSession = UserSession.builder()
          .id(fromString(Objects.requireNonNull(multiValueMap.getFirst("session-id"))))
          .logLevels(List.of(INFO, DEBUG, WARN, ERROR))
          .build();
      userSessionService.addUserSession(userSession);
    } else if (headers.get(StompHeaderAccessor.MESSAGE_TYPE_HEADER, SimpMessageType.class) == SimpMessageType.DISCONNECT
        && Objects.equals(multiValueMap.getFirst("role"), "user")) {
      userSessionService.deleteSession(
          fromString(Objects.requireNonNull(headers.get(StompHeaderAccessor.SESSION_ID_HEADER, String.class))));
    }
    return message;
  }
}