from dataclasses import dataclass, field

from connectivity.server_communication.domain.base_domain import BaseDomain


@dataclass
class Sensor(BaseDomain):
    sensor_name: str
    value: float = field(default=0.0)