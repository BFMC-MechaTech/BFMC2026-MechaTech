import random
from time import sleep, time
import cv2
from websocket import WebSocket

from auxiliary.ControlBase import ControlBase
from connectivity.logger.logger import Logger
from connectivity.server_communication.domain.coordinate import Coordinate
from connectivity.server_communication.stomp_websocket.listener import StompWebsocketListener
from connectivity.server_communication.stomp_websocket.client import StompWebsocketClient
from connectivity.server_communication.stomp_websocket.command import StompCommand
from connectivity.server_communication.stomp_websocket.stomp_message_preparer.frame_creator import StompFrameCreator
from connectivity.server_communication.stomp_websocket.sender import StompWebsocketSender
from connectivity.server_communication.domain.sensor import Sensor
from connectivity.server_communication.stomp_websocket.tcp_connection.tcp_client import TcpClient
from connectivity.server_communication.stomp_websocket.tcp_connection.tcp_connector import TcpConnector
from connectivity.server_communication.stomp_websocket.udp_explorer import UdpExplorer
import socket

# 3 634

# 1 080
# 350
# 1420

def send_image_spec_webrtc():
    server_ip, server_port = UdpExplorer().discover_server()
    ws = StompWebsocketClient(server_ip, server_port)
    logger = Logger(ws)

    vcts = VideoCaptureThreadSpec()
    occt = OpenCVCameraTrackAdapter(vcts) # frame factory goes here
    a = WebRTCClient(occt, ws, logger)
    while True:
        sleep(1)

def send_image_spec():
    server_ip, server_port = UdpExplorer().discover_server(9001, "Mechatech server port:")
    ws = StompWebsocketClient(server_ip, server_port)

    # cam_set = (
    #     "nvarguscamerasrc ! "
    #     "video/x-raw(memory:NVMM), width=1280, height=720, framerate=60/1, format=NV12 ! "
    #     "nvvidconv ! "
    #     "nvvidconv flip-method=2 ! "
    #     "videoconvert ! "
    #     "video/x-raw, format=BGR ! "
    #     "appsink"
    # )
    # cap = cv2.VideoCapture(cam_set, cv2.CAP_GSTREAMER)
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Could not open webcam.")
        quit()
    try:
        i = 0
        my_time = time()
        while not (cv2.waitKey(1) & 0xFF == ord('q')):
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read frame.")
                break
            
            ws.send_image(frame, "/app/images/create")
            i += 1
            if time() - my_time >= 1:
                print(i)
                i = 0
                my_time = time()

            cv2.imshow("Captured Image", frame)
    finally:
        cap.release()
        cv2.destroyAllWindows()

def send_coordinate_data_spec():
    server_ip, server_port = UdpExplorer().discover_server()
    ws = StompWebsocketClient(server_ip, server_port)
    x = 0
    y = 0

    while True:
        sleep(0.1)
        data = Coordinate(x, y, 0)
        print(data.to_json())
        x += random.randint(1, 2) / 150
        x -= random.randint(0, 1) / random.randint(2, 150)
        y += random.randint(1, 4) / 150

        ws.send_message(data, "/app/coordinates/create")


def send_log_spec():

    class Asd:
        def __init__(self, logger):
            self.__logger = logger

        def do_something(self, number):
            self.__logger.info(number)
            # self.__logger.debug(number)
            # self.__logger.warn(number)
            # self.__logger.error(number)

    server_ip, server_port = UdpExplorer().discover_server(9001, "Mechatech server port:")
    ws = StompWebsocketClient(server_ip, server_port)
    logger = Logger(ws)
    asd = Asd(logger)

    # start_time = time()
    # action = 0

    while True:
        sleep(1)
        # action += 1
        # if time() - start_time >= 1:
        #     print(action)
        #     action = 0
        #     start_time = time()
        asd.do_something("action")

def send_sensors_spec():
    lista = [
        # "front left distance",
        # "front right distance",
        # "left distance",
        # "right distance",
        # "rear distance",
        "measured speed",
        # "relative angle",
        # "direction",
    ]

    server_ip, server_port = UdpExplorer().discover_server()
    ws = StompWebsocketClient(server_ip, server_port)

    while True:
        sleep(1)
        for e in lista:
            sleep(0.02)
            if e == "direction":
                ws.send_message(Sensor(e, random.randint(0, 3)), "/app/sensors/create")
            else:
                ws.send_message(Sensor(e, random.randint(0, 90)), "/app/sensors/create")

def listen_data_spec():
    destination = "/topic/buttons"
    websocket = WebSocket()
    listener = StompWebsocketListener(websocket)
    ws = StompWebsocketClient(
        websocket=websocket,
        stomp_websocket_listener=listener
    )
    ws.__connect()
    ws.subscribe(destination)
    ws.start_listener()
    i = 0
    while i < 2:
        i += 1
        sleep(10)
        print(listener.get_data_from_subscription(listener.get_subscription_id_by_destination(destination)))
        print(ControlBase().is_start_signal())
        print(ControlBase().is_stop_signal())

    ws.unsubscribe(destination)


def communication_to_bfmc_server():
    udp_explorer = UdpExplorer()
    connector = TcpConnector(udp_explorer, None)
    tcp_socket = connector.get_tcp_socket()
    sleep(1)
    # receiver = TcpReceiver(tcp_socket)
    client = TcpClient(tcp_socket)

    print("ready")

    try:
        # if connector.connected:
        # Example: Subscribe to location updates for device 3
        client.__subscribe_to_location(3, 1.0)
        print("subs")

        # Example: Send some position updates
        for i in range(10):
            print("sending")
            client.send_position(10.0 + i, 20.0 + i)
            client.send_rotation(45.0 * i)
            client.send_speed(5.0 + i)
            print("sent")
            sleep(1)

        # Keep the main thread alive
        while True:
            print("wait")
            sleep(1)

    except KeyboardInterrupt:
        print("\nStopping client...")
        client.unsubscribe_from_location()
    finally:
        connector.stop()

def udp_sniffer():
    sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0003))

    print("Listening for UDP packets... (Press Ctrl+C to stop)")
    try:
        while True:
            packet, addr = sock.recvfrom(65535)
            ip_header = packet[14:34]
            protocol = ip_header[9]

            if protocol == 17:  # UDP
                src_ip = ".".join(map(str, packet[26:30]))
                dst_ip = ".".join(map(str, packet[30:34]))

                udp_header = packet[34:42]
                src_port = int.from_bytes(udp_header[0:2], "big")
                dst_port = int.from_bytes(udp_header[2:4], "big")

                data = packet[42:]  # UDP payload starts after 42 bytes
                print(f"\nUDP Packet from {src_ip}:{src_port} to {dst_ip}:{dst_port}")
                print(f"Data (bytes): {data}")
                try:
                    print(f"Data (utf-8): {data.decode('utf-8')}")
                except UnicodeDecodeError:
                    print("Data is not valid UTF-8 text.")
    except KeyboardInterrupt:
        print("\nStopped.")

if __name__ == "__main__":
    udp_sniffer()
