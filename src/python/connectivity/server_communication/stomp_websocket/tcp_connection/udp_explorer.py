from socket import socket, SOL_SOCKET, SO_BROADCAST, AF_INET, SOCK_DGRAM


class UdpExplorer:
    def __init__(self):
        pass
        # "Mechatech server port:" or "(-.-)listening on:"
        # 9000 or 9001

    def discover_server(self, udp_port, starting_message):
        udp_socket = socket(AF_INET, SOCK_DGRAM)
        udp_socket.settimeout(4)
        udp_socket.setsockopt(SOL_SOCKET, SO_BROADCAST, 1)
        udp_socket.bind(('', udp_port))

        while True:
            try:
                raw_data, addr = udp_socket.recvfrom(4096)
                message = raw_data.decode('utf-8', errors='replace').strip()
                if starting_message in message:
                    port_str = message.split(starting_message)[-1].strip()
                    server_port = int(port_str)
                    server_address = addr[0]
                    return server_address, server_port
            except Exception:
                break
            finally:
                udp_socket.close()
