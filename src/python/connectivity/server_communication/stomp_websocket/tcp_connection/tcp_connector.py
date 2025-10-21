from socket import socket, AF_INET, SOCK_STREAM


class TcpConnector:
    def __init__(self, udp_explorer, logger):
        self.__tcp_socket = None
        self.__logger = logger
        self.__connect_to_server(udp_explorer)

    def get_tcp_socket(self):
        return self.__tcp_socket

    def __connect_to_server(self, udp_explorer):
        try:
            server_address, server_port = udp_explorer.discover_server(9000, "(-.-)listening on:")
            self.__tcp_socket = socket(AF_INET, SOCK_STREAM)
            self.__tcp_socket.connect((server_address, server_port))
            self.__logger.debug('Connected to Bosch server')
        except Exception:
            self.__logger.warn('Failed to connect to server')

    def stop(self):
        if self.__tcp_socket:
            self.__tcp_socket.close()