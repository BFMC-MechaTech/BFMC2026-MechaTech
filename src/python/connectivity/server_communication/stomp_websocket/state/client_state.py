from time import sleep
from websocket import WebSocket

from connectivity.server_communication.stomp_websocket.command import StompCommand
from connectivity.server_communication.stomp_websocket.stomp_message_preparer.frame_creator import StompFrameCreator


class ClientState:

    BINARY_CONTENT_TYPE = "application/octet-stream"
    JSON_CONTENT_TYPE = "application/json;charset=utf-8"

    def __init__(self):
        self._websocket = None
        self._sender = None
        self._listener = None
        self._subscription_manager = None
        self._host = None
        self._port = None

    def _send(self, command, headers, data=""):
        frame = StompFrameCreator.create_frame(
            command.name, headers, data
        )
        self._sender.add_message_for_sending(frame)

    def _connect_frame(self):
        self._send(
            StompCommand.CONNECT,
            {
                "accept-version": "1.2",
                "host": self._host,
                "role": "car"
            }
        )

    def _stop_threads(self):
        sleep(0.5)
        self._sender.stop()
        self._listener.stop()

    def send_message(self, message, destination):
        pass

    def send_image(self, frame, destination):
        pass

    def subscribe(self, destination, callback):
        pass

    def unsubscribe(self, destination):
        pass

    def disconnect(self):
        pass
