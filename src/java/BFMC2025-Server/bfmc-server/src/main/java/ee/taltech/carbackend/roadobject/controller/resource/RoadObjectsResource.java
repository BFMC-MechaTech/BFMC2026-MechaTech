package ee.taltech.carbackend.roadobject.controller.resource;

import java.util.List;
import lombok.Value;

@Value
public class RoadObjectsResource {
  List<RoadObjectResource> roadObjects;
}
