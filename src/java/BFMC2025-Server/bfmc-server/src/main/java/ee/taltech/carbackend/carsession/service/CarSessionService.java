package ee.taltech.carbackend.carsession.service;

import ee.taltech.carbackend.carsession.domain.CarSession;
import lombok.Getter;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Getter
@Service
@RequiredArgsConstructor
public class CarSessionService {

  private CarSession carSession;

  public void createCarSession() {
    carSession = new CarSession();
  }

  public void deleteCarSession() {
    carSession = null;
  }
}
