from dataclasses import dataclass
from typing import Literal

@dataclass
class TrackedObject:
    name: str
    x: float
    y: float
    heading: float
    source: Literal['depth', 'estimation', 'simulation']
    light_state: str | None