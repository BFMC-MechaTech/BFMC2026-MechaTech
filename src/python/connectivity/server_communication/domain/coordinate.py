from dataclasses import dataclass, field

from connectivity.server_communication.domain.base_domain import BaseDomain


@dataclass
class Coordinate(BaseDomain):
    x: float
    y: float
