import json

from connectivity.server_communication.bosch_server_communication.tcp_listener import TcpListener
from connectivity.server_communication.bosch_server_communication.tcp_connector import TcpConnector
from connectivity.server_communication.subscription_manager import SubscriptionManager


class TcpClient:
    def __init__(self, logger, device_id):
        tcp_socket_sender, tcp_socket_listener = TcpConnector(logger).connect_to_server()
        self.__subscription_manager = SubscriptionManager()
        self.__subscription_manager.subscribe("/GPS", lambda x: None)
        if tcp_socket_sender == None:
            return
        self.__tcp_socket = tcp_socket_sender
        self.__listener = TcpListener(tcp_socket_listener, self.__subscription_manager)
        self.__subscribe_to_location(device_id)

    def subscribe(self, topic, callback):
        self.__subscription_manager.subscribe(topic, callback)

    def unsubscribe(self, topic):
        self.__subscription_manager.remove_subscription(topic)

    def __unsubscribe_from_location(self):
        self.__send_message("locIDubsub", {})

    def send_position(self, x, y):
        self.__send_message("devicePos", {
            "value1": x,
            "value2": y
        })

    def send_rotation(self, rotation):
        self.__send_message("deviceRot", {
            "value1": rotation
        })

    def send_speed(self, speed):
        self.__send_message("deviceSpeed", {
            "value1": speed
        })

    def send_road_object(self, road_object_id, x, y):
        self.__send_message("historyData", {
            "value1": road_object_id,
            "value2": x,
            "value3": y
        })

    def stop(self):
        self.__unsubscribe_from_location()
        self.__tcp_socket.close()
        self.__listener.stop()

    def __subscribe_to_location(self, device_id=3, frequency=1.0):
        self.__send_message("locIDsub", {
            "locID": device_id,
            "freq": frequency
        })

    def __send_message(self, message_type, values):
        message = {
            "reqORinfo": "info",
            "type": message_type,
            **values
        }
        try:
            self.__tcp_socket.send(json.dumps(message).encode())
        except Exception:
            pass
