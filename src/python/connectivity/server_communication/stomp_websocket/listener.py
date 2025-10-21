import json
from threading import Thread

from auxiliary.ControlBase import ControlBase
from connectivity.server_communication.stomp_websocket.command import StompCommand


class StompWebsocketListener:
    def __init__(self, websocket, subscription_manager):
        self.__control_base = ControlBase()
        self.__websocket = websocket
        self.__running = True
        self.__subscription_manager = subscription_manager
        self.__listener_thread = Thread(target=self.__listen, daemon=True)
        self.__listener_thread.start()

    def stop(self):
        self.__running = False

    def __listen(self):
        while self.__running:
            data = self.__get_payload(self.__websocket.recv())
            if data["command"] != StompCommand.MESSAGE.name:
                continue

            mode = json.loads(data["payload"].strip()).get("mode", None)
            if mode is not None:
                self.__control_base.set_button_signal(mode)

            subscription_id = self.__subscription_manager.get_subscription_id_by_destination(data["headers"]["destination"])
            self.__subscription_manager.add_data_to_subscription(subscription_id, data["payload"])
    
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
