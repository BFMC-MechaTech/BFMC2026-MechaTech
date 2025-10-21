from enum import Enum


class StompCommand(Enum):
    CONNECT = 0
    DISCONNECT = 1
    SEND = 2
    SUBSCRIBE = 3
    UNSUBSCRIBE = 4
    MESSAGE = 5
