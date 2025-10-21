import json

class TcpClient:
    def __init__(self, tcp_socket):
        self.tcp_socket = tcp_socket
        self.__subscribe_to_location()

    def __send_message(self, message_type, values):
        message = {
            "reqORinfo": "info",
            "type": message_type,
            **values
        }
        try:
            self.tcp_socket.send(json.dumps(message).encode())
        except Exception:
            pass

    def __subscribe_to_location(self, device_id=3, frequency=1.0):
        self.__send_message("locIDsub", {
            "locID": device_id,
            "freq": frequency
        })

    def unsubscribe_from_location(self):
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
