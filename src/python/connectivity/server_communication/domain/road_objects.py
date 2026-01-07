from dataclasses import dataclass, field
from typing import List

from connectivity.server_communication.domain.base_domain import BaseDomain
from connectivity.server_communication.domain.road_objects import RoadObject


@dataclass
class RoadObjects(BaseDomain):
    road_objects: List[RoadObject] = field(default_factory=list)
