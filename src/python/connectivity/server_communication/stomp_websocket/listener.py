import json

from connectivity.server_communication.stomp_websocket.command import StompCommand
from connectivity.common.thread_worker import ThreadWorker


class StompWebsocketListener(ThreadWorker):
    def __init__(self, websocket, subscription_manager):
        self.__websocket = websocket
        self.__subscription_manager = subscription_manager
        super().__init__()

    def stop(self):
        self._stop_thread()

    def _thread_loop(self):
        while self._is_thread_running():
            data = self.__get_payload(self.__websocket.recv())
            if data["command"] != StompCommand.MESSAGE.name:
                continue

            self.__subscription_manager.publish(data["headers"]["destination"], json.loads(data["payload"].strip()))
    
    def __get_payload(self, message):
        sections = message.split("\n\n")
        
        lines = sections[0].split("\n")
        command = lines[0]
        headers = {key.strip(): value.strip() for key, value in (line.split(":") for line in lines[1:])}
        
        payload = sections[1].replace("\x00", "")
        
        return {
            "command": command,
            "headers": headers,
            "payload": payload
        }
