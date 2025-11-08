from auxiliary.ControlBase import ControlBase
from decisive.OperationalFlow import Operator

from connectivity.server_communication.middle_communication import MiddleCommunicator
from connectivity.server_communication.stomp_websocket.client import StompWebsocketClient
from connectivity.server_communication.stomp_websocket.tcp_connection.udp_explorer import UdpExplorer
from connectivity.server_communication.subscription_manager import SubscriptionManager


if __name__ == '__main__':
    control_base = ControlBase()
    subscription_manager = SubscriptionManager()
    server_ip, server_port = UdpExplorer().discover_server(9001, "Mechatech server port:")
    websocket_client = StompWebsocketClient(subscription_manager, server_ip, server_port)

    control_base.initialize(websocket_client, '/dev/ttyACM0', subscription_manager)
    websocket_client.subscribe('/topic/buttons', control_base.set_button_signal)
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