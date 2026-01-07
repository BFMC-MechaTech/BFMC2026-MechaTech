from dataclasses import dataclass, field
from typing import List
from connectivity.server_communication.domain.base_domain import BaseDomain
from connectivity.server_communication.domain.coordinate import Coordinate

@dataclass
class Coordinates(BaseDomain):
    coordinates: List[Coordinate] = field(default_factory=list)
