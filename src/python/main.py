from auxiliary.ControlBase import ControlBase
from decisive.OperationalFlow import Operator

from connectivity.server_communication.middle_communication import MiddleCommunicator
from connectivity.server_communication.stomp_websocket.client import StompWebsocketClient


if __name__ == '__main__':
    control_base = ControlBase()
    websocket_client = StompWebsocketClient()

    control_base.initialize(websocket_client, '/dev/ttyACM0')
    websocket_client.subscribe('/topic/buttons', control_base.set_button_signal)
    websocket_client.subscribe('/topic/buttons/control', control_base.set_control_signal)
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