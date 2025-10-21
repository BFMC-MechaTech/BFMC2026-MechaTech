from dataclasses import dataclass, field

from connectivity.server_communication.domain.base_domain import BaseDomain


@dataclass
class Coordinate(BaseDomain):
    x: float
    y: float
    quality: float = field(default=0.0)
