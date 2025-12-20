from time import sleep
from websocket import WebSocket

from connectivity.server_communication.stomp_websocket.stomp_message_preparer.image_preparer import ImagePreparer
from connectivity.server_communication.stomp_websocket.stomp_message_preparer.frame_creator import StompFrameCreator
from connectivity.server_communication.stomp_websocket.command import StompCommand
from connectivity.server_communication.stomp_websocket.listener import StompWebsocketListener
from connectivity.server_communication.stomp_websocket.sender import StompWebsocketSender
from connectivity.server_communication.subscription_manager import SubscriptionManager
from connectivity.server_communication.udp_explorer import UdpExplorer
from connectivity.server_communication.stomp_websocket.state.connected_state import ConnectedState
from connectivity.server_communication.stomp_websocket.state.client_state import ClientState


class StompWebsocketClient:
    def __init__(self):
        try:
            server_ip, server_port = UdpExplorer().discover_server(
                9001, "Mechatech server port:"
            )
            self.__state = ConnectedState()
            self.__state._websocket = WebSocket()
            self.__state._host = server_ip
            self.__state._port = server_port
            self.__state._websocket.connect(f"ws://{server_ip}:{server_port}/ws")
            self.__state._subscription_manager = SubscriptionManager()
            self.__state._sender = StompWebsocketSender(self.__state._websocket)
            self.__state._connect_frame()
            self.__state._listener = StompWebsocketListener(
                self.__state._websocket,
                self.__state._subscription_manager
            )
        except Exception as e:
            print("Connection to MechaTech server failed:", e)
            self.__state = ClientState()

    def send_message(self, message, destination):
        self.__state.send_message(message, destination)

    def send_image(self, frame, destination):
        self.__state.send_image(frame, destination)

    def subscribe(self, destination, callback):
        self.__state.subscribe(destination, callback)

    def unsubscribe(self, destination):
        self.__state.unsubscribe(destination)

    def close(self):
        self.__state.disconnect()

    def __del__(self):
        self.close()
