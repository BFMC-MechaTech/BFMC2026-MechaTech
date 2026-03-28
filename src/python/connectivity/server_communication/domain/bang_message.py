from dataclasses import dataclass

from connectivity.server_communication.domain.base_domain import BaseDomain


@dataclass
class BangMessage(BaseDomain):
    message: str
