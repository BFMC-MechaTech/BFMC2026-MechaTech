from dataclasses import dataclass
from typing import Callable
import uuid


@dataclass
class Subscription:
    id: uuid.UUID
    topic: str
    callback: Callable
