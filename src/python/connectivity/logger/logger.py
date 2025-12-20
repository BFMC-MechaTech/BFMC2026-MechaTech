from connectivity.logger.log import Log
from connectivity.logger.log_level_type import LogLevelType


class Logger:
    def __init__(self, stomp_websocket_client):
        self.__stomp_websocket_client = stomp_websocket_client

    def info(self, message):
        self.__send(Log(message=message, level=LogLevelType.INFO.value))

    def debug(self, message):
        self.__send(Log(message=message, level=LogLevelType.DEBUG.value))

    def error(self, message):
        self.__send(Log(message=message, level=LogLevelType.ERROR.value))

    def warn(self, message):
        self.__send(Log(message=message, level=LogLevelType.WARN.value))

    def __send(self, log):
        self.__stomp_websocket_client.send_message(log, "/app/logs/create")
        print(log.message)
