package ee.taltech.carbackend;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.data.web.SpringDataWebAutoConfiguration;
import org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration;
import org.springframework.scheduling.annotation.EnableScheduling;

@EnableScheduling
@SpringBootApplication(exclude = {SpringDataWebAutoConfiguration.class, DataSourceAutoConfiguration.class})
public class CarServerApplication {
  public static void main(String[] args) {
    SpringApplication.run(CarServerApplication.class, args);
  }
}
