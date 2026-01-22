package ee.taltech.carbackend.coordinate.controller.resource;

import java.util.List;
import lombok.Value;

@Value
public class CoordinatesResource {
  List<CoordinateResource> coordinates;
}


