from connectivity.server_communication.bosch_server_communication.udp_listener import UdpListener
from connectivity.server_communication.subscription_manager import SubscriptionManager
from socket import socket, SOL_SOCKET, SO_BROADCAST, AF_INET, SOCK_DGRAM


class UdpClient:
    MIN_ACTIVITY_PERIOD = 5

    def __init__(self, logger):
        self.__logger = logger
        self.__udp_socket = self.__connect_to_udp_server()
        self.__subscription_manager = SubscriptionManager()
        self.__subscription_manager.subscribe("/semaphore_states", lambda x: None)
        if self.__udp_socket == None:
            return
        self.__listener = UdpListener(self.__udp_socket, self.__subscription_manager, logger)

    def __connect_to_udp_server(self):
        try:
            udp_socket = socket(AF_INET, SOCK_DGRAM)
            udp_socket.settimeout(self.MIN_ACTIVITY_PERIOD)
            udp_socket.setsockopt(SOL_SOCKET, SO_BROADCAST, 1)
            udp_socket.bind(('', 5007))
            self.__logger.debug('Connected to Semaphores server')
            return udp_socket
        except Exception:
            self.__logger.warn('Failed to connect to Semaphores server')
        return None

    def subscribe(self, topic, callback):
        self.__subscription_manager.subscribe(topic, callback)

    def unsubscribe(self, topic):
        self.__subscription_manager.remove_subscription(topic)

    def stop(self):
        self.__udp_socket.close()
        self.__listener.stop()