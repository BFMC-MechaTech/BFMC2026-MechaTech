from dataclasses import dataclass, field

from connectivity.server_communication.domain.base_domain import BaseDomain


@dataclass
class RoadObject(BaseDomain):
    id: int
    name: str
    x: float
    y: float
    heading: float
    traffic_light_state: str | None = None # "red" | "yellow" | "green" | None
