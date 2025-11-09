from time import sleep
from websocket import WebSocket

from connectivity.server_communication.stomp_websocket.stomp_message_preparer.image_preparer import ImagePreparer
from connectivity.server_communication.stomp_websocket.stomp_message_preparer.frame_creator import StompFrameCreator
from connectivity.server_communication.stomp_websocket.command import StompCommand
from connectivity.server_communication.stomp_websocket.listener import StompWebsocketListener
from connectivity.server_communication.stomp_websocket.sender import StompWebsocketSender
from connectivity.server_communication.subscription_manager import SubscriptionManager
from connectivity.server_communication.udp_explorer import UdpExplorer


class StompWebsocketClient:

    __BINARY_CONTENT_TYPE = "application/octet-stream"
    __JSON_CONTENT_TYPE = "application/json;charset=utf-8"

    def __init__(self):
        server_ip, server_port = UdpExplorer().discover_server(9001, "Mechatech server port:")
        self.__websocket = WebSocket()
        self.__host = server_ip
        self.__port = server_port
        self.__websocket.connect(f"ws://{self.__host}:{self.__port}/ws")
        self.__subscription_manager = SubscriptionManager()
        self.__sender = StompWebsocketSender(self.__websocket)
        self.__connect()
        self.__listener = StompWebsocketListener(self.__websocket, self.__subscription_manager)

    def send_message(self, message, destination):
        data = message.to_json()
        self.__send(StompCommand.SEND,
            {
                "destination": destination,
                "content-type": self.__JSON_CONTENT_TYPE,
                "content-length": len(data)
            },
            data
        )

    def send_image(self, frame, destination):
        blur_frame = ImagePreparer.resize_for_send(frame)
        encoded_image = ImagePreparer.convert_image_to_bytes_with_webp(blur_frame)
        message_frame = StompFrameCreator.create_frame(
            StompCommand.SEND.name,
            {
                "destination": destination,
                "content-type": self.__BINARY_CONTENT_TYPE,
                "content-length": len(encoded_image)
            },
            encoded_image)
        self.__sender.send(message_frame)

    def subscribe(self, destination, callback):
        self.__subscription_manager.subscribe(destination, callback)
        subscription_id = self.__subscription_manager.get_id_by_topic(destination)
        self.__send(StompCommand.SUBSCRIBE, {
            "id": subscription_id,
            "destination": destination,
            "ack": "auto"
        })

    def unsubscribe(self, destination):
        subscription_id = self.__subscription_manager.get_id_by_topic(destination)
        self.__send(StompCommand.UNSUBSCRIBE, {"id": subscription_id})
        self.__subscription_manager.remove_subscription(destination)
    
    def __stop_threads(self):
        sleep(0.5)
        self.__sender.stop()
        self.__listener.stop()

    def __disconnect(self):
        self.__send(StompCommand.DISCONNECT, {
            "receipt": 77,
            "role": "car"
        })
        self.__stop_threads()
        self.__websocket.close()
    
    def __send(self, command, headers, data = ""):
        message_frame = StompFrameCreator.create_frame(command.name, headers, data)
        self.__sender.add_message_for_sending(message_frame)

    def __del__(self):
        self.__disconnect()

    def __connect(self):
        self.__send(
            StompCommand.CONNECT,
            {
                "accept-version": "1.2",
                "host": self.__host,
                "role": "car"
            })
