from socket import socket, AF_INET, SOCK_STREAM

from connectivity.server_communication.udp_explorer import UdpExplorer


class TcpConnector:
    def __init__(self, logger):
        self.__logger = logger

    def connect_to_server(self):
        try:
            server_address, server_port = UdpExplorer().discover_server(9000, "(-.-)listening on:")
            tcp_socket_sender = socket(AF_INET, SOCK_STREAM)
            tcp_socket_sender.connect((server_address, server_port))
            tcp_socket_listener = socket(AF_INET, SOCK_STREAM)
            tcp_socket_listener.connect((server_address, server_port))
            self.__logger.debug('Connected to Traffic Communication server')
            return tcp_socket_sender, tcp_socket_listener
        except Exception:
            self.__logger.warn('Failed to connect to Traffic Communication server')
        return None, None