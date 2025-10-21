from auxiliary.ControlBase import ControlBase
from decisive.OperationalFlow import Operator

from connectivity.server_communication.middle_communication import MiddleCommunicator
from connectivity.server_communication.stomp_websocket.client import StompWebsocketClient
from connectivity.server_communication.stomp_websocket.udp_explorer import UdpExplorer


if __name__ == '__main__':
    control_base = ControlBase()
    udp_explorer = UdpExplorer()
    server_ip, server_port = udp_explorer.discover_server(9001, "Mechatech server port:")
    websocket_client = StompWebsocketClient(server_ip, server_port)

    control_base.initialize(websocket_client, '/dev/ttyACM0', udp_explorer)
    websocket_client.subscribe('/topic/buttons')
    control_base.camera.startSending()
    control_base.augmentator.start()

    MiddleCommunicator(websocket_client)
    operator = Operator()
    while not control_base.is_start_signal():
        continue

    operator.startOperation(True)
    while not control_base.is_stop_signal():
        operator.tickForOperation()
    control_base.call_exit_handler()