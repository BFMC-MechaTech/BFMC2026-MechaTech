import random
import json
from time import sleep, time
import cv2
 
from connectivity.logger.logger import Logger
from connectivity.server_communication.domain.coordinate import Coordinate
from connectivity.server_communication.domain.coordinates import Coordinates
from connectivity.server_communication.stomp_websocket.client import StompWebsocketClient
from connectivity.server_communication.domain.sensor import Sensor
from connectivity.server_communication.bosch_server_communication.tcp_client import TcpClient
import socket
from connectivity.server_communication.domain.road_object import RoadObject
from connectivity.server_communication.domain.road_objects import RoadObjects
from connectivity.server_communication.enum.road_object_type import RoadObjectType
from connectivity.server_communication.bosch_server_communication.udp_client import UdpClient

# 3 634
 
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
    ws = StompWebsocketClient()
 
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
    ws = StompWebsocketClient()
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

def send_track_coordinates_data_spec():
    ws = StompWebsocketClient()
    
    "1(0.03,2.11) -> 2(0.35,2.1) -> 3(0.69,2.11) -> 4(1.03,2.11) -> 5(1.39,2.07) -> 6(1.65,1.9) -> 7(1.91,1.71) -> 8(2.21,1.71) -> 9(2.55,1.71) -> 10(2.9,1.73) -> 11(3.24,1.69) -> 12(3.58,1.62) -> 13(3.9,1.52) -> 14(4.24,1.37) -> 15(4.57,1.2) -> 16(4.85,1.01) -> 17(5.15,0.86) -> 18(5.44,0.71) -> 19(5.78,0.54) -> 20(6.15,0.43) -> 21(6.53,0.35) -> 22(6.93,0.33) -> 23(7.29,0.33) -> 24(7.67,0.3) -> 25(8.05,0.31) -> 26(8.44,0.39) -> 27(8.7,0.6) -> 28(9.04,0.72) -> 29(9.42,0.71) -> 30(9.79,0.71) -> 31(10.15,0.72) -> 32(10.59,0.72) -> 33(10.83,0.46) -> 34(11.14,0.26) -> 35(11.49,0.28) -> 36(11.78,0.46) -> 37(12.02,0.68) -> 73(11.97,0.97) -> 74(11.87,1.22) -> 75(11.64,1.48) -> 76(11.5,1.79) -> 77(11.49,2.14) -> 78(11.5,2.49) -> 79(11.49,2.79) -> 80(11.47,3.11) -> 81(11.47,3.41) -> 82(11.47,3.69) -> 83(11.47,4.02) -> 84(11.47,4.33) -> 85(11.47,4.64) -> 86(11.46,4.97) -> 87(11.46,5.18) -> 88(11.28,5.87) -> 211(11.51,6.47) -> 212(11.49,6.82) -> 213(11.5,7.13) -> 214(11.49,7.51) -> 107(11.31,8.16) -> 302(11.53,8.83) -> 303(11.51,9.11) -> 304(11.5,9.42) -> 305(11.5,9.83) -> 123(11.27,10.48) -> 124(11.97,10.31) -> 125(12.35,10.31) -> 126(12.72,10.32) -> 127(13.08,10.31) -> 128(13.33,10.32) -> 129(13.63,10.32) -> 130(13.95,10.3) -> 131(14.2,10.08) -> 132(14.44,9.83) -> 133(14.5,9.51) -> 134(14.5,9.13) -> 135(14.5,8.79) -> 136(14.5,8.49) -> 137(14.5,8.16) -> 138(14.5,7.83) -> 139(14.51,7.51) -> 140(14.52,7.17) -> 141(14.61,6.85) -> 142(14.77,6.54) -> 143(15.06,6.34) -> 144(15.37,6.2) -> 145(15.72,6.15) -> 146(16.06,6.14) -> 147(16.4,6.14) -> 148(16.71,6.2) -> 149(17.03,6.31) -> 150(17.29,6.52) -> 151(17.46,6.77) -> 152(17.57,7.07) -> 153(17.6,7.36) -> 154(17.6,7.68) -> 155(17.59,7.9) -> 156(17.59,8.22) -> 157(17.59,8.54) -> 158(17.59,8.83) -> 159(17.59,9.13) -> 160(17.57,9.41) -> 161(17.55,9.72) -> 162(17.52,10.02) -> 163(17.38,10.28) -> 164(17.17,10.48) -> 165(16.91,10.64) -> 166(16.61,10.72) -> 167(16.32,10.73) -> 168(16.01,10.73) -> 169(15.71,10.73) -> 170(15.41,10.74) -> 171(15.15,10.95) -> 172(14.91,11.17) -> 176(14.64,11.17) -> 177(14.35,11.09) -> 178(14.14,10.89) -> 179(13.96,10.72) -> 180(13.56,10.72) -> 181(13.25,10.72) -> 182(12.95,10.72) -> 183(12.61,10.72) -> 184(12.31,10.72) -> 185(11.98,10.7) -> 123(11.27,10.48) -> 186(10.59,10.7) -> 187(10.28,10.7) -> 188(9.95,10.68) -> 189(9.61,10.66) -> 190(9.31,10.57) -> 191(9.12,10.41) -> 192(8.92,10.21) -> 193(8.83,9.92) -> 194(8.79,9.66) -> 195(8.79,9.34) -> 196(8.8,9.02) -> 197(8.85,8.71) -> 198(8.97,8.42) -> 199(9.19,8.2) -> 200(9.48,8.03) -> 201(9.79,7.98) -> 202(10.12,7.98) -> 203(10.38,7.98) -> 204(10.63,7.98) -> 107(11.31,8.16) -> 215(11.95,7.95) -> 216(12.27,7.96) -> 217(12.59,7.96) -> 218(12.91,7.92) -> 219(13.19,7.79) -> 220(13.39,7.56) -> 221(13.44,7.26) -> 222(13.46,6.94) -> 223(13.46,6.64) -> 224(13.35,6.37) -> 225(13.14,6.13) -> 226(12.85,6.05) -> 227(12.55,6.04) -> 228(12.25,6.04) -> 229(11.98,6.04) -> 88(11.28,5.87) -> 238(11.07,5.16) -> 239(11.1,4.85) -> 240(11.11,4.52) -> 241(11.1,4.2) -> 242(11.1,3.88) -> 243(11.1,3.54) -> 244(11.1,3.2) -> 245(11.1,2.84) -> 246(11.11,2.49) -> 247(11.11,2.16) -> 248(11.1,1.8) -> 249(10.97,1.46) -> 250(10.65,1.17) -> 32(10.59,0.72) -> 33(10.83,0.46) -> 34(11.14,0.26) -> 35(11.49,0.28) -> 36(11.78,0.46) -> 37(12.02,0.68) -> 38(12.36,0.71) -> 39(12.72,0.71) -> 40(13.12,0.71) -> 41(13.51,0.71) -> 42(13.89,0.71) -> 43(14.27,0.71) -> 44(14.64,0.71) -> 45(14.98,0.71) -> 46(15.32,0.71) -> 47(15.65,0.71) -> 48(15.95,0.71) -> 49(16.31,0.71) -> 50(16.65,0.72) -> 51(16.99,0.71) -> 52(17.34,0.72)"
    
    track_coordinates = [
        Coordinate(x=0.03, y=2.11),
        Coordinate(x=0.35, y=2.1),
        Coordinate(x=0.69, y=2.11),
        Coordinate(x=1.03, y=2.11),
        Coordinate(x=1.39, y=2.07),
        Coordinate(x=1.65, y=1.9),
        Coordinate(x=1.91, y=1.71),
        Coordinate(x=2.21, y=1.71),
        Coordinate(x=2.55, y=1.71),
        Coordinate(x=2.9, y=1.73),
        Coordinate(x=3.24, y=1.69),
        Coordinate(x=3.58, y=1.62),
        Coordinate(x=3.9, y=1.52),
        Coordinate(x=4.24, y=1.37),
        Coordinate(x=4.57, y=1.2),
        Coordinate(x=4.85, y=1.01),
        Coordinate(x=5.15, y=0.86),
        Coordinate(x=5.44, y=0.71),
        Coordinate(x=5.78, y=0.54),
        Coordinate(x=6.15, y=0.43),
        Coordinate(x=6.53, y=0.35),
        Coordinate(x=6.93, y=0.33),
        Coordinate(x=7.29, y=0.33),
        Coordinate(x=7.67, y=0.3),
        Coordinate(x=8.05, y=0.31),
        Coordinate(x=8.44, y=0.39),
        Coordinate(x=8.7, y=0.6),
        Coordinate(x=9.04, y=0.72),
        Coordinate(x=9.42, y=0.71),
        Coordinate(x=9.79, y=0.71),
        Coordinate(x=10.15, y=0.72),
        Coordinate(x=10.59, y=0.72),
        Coordinate(x=10.83, y=0.46),
        Coordinate(x=11.14, y=0.26),
        Coordinate(x=11.49, y=0.28),
        Coordinate(x=11.78, y=0.46),
        Coordinate(x=12.02, y=0.68),
        Coordinate(x=11.97, y=0.97),
        Coordinate(x=11.87, y=1.22),
        Coordinate(x=11.64, y=1.48),
        Coordinate(x=11.5, y=1.79),
        Coordinate(x=11.49, y=2.14),
        Coordinate(x=11.5, y=2.49),
        Coordinate(x=11.49, y=2.79),
        Coordinate(x=11.47, y=3.11),
        Coordinate(x=11.47, y=3.41),
        Coordinate(x=11.47, y=3.69),
        Coordinate(x=11.47, y=4.02),
        Coordinate(x=11.47, y=4.33),
        Coordinate(x=11.47, y=4.64),
        Coordinate(x=11.46, y=4.97),
        Coordinate(x=11.46, y=5.18),
        Coordinate(x=11.28, y=5.87),
        Coordinate(x=11.51, y=6.47),
        Coordinate(x=11.49, y=6.82),
        Coordinate(x=11.5, y=7.13),
        Coordinate(x=11.49, y=7.51),
        Coordinate(x=11.31, y=8.16),
        Coordinate(x=11.53, y=8.83),
        Coordinate(x=11.51, y=9.11),
        Coordinate(x=11.5, y=9.42),
        Coordinate(x=11.5, y=9.83),
        Coordinate(x=11.27, y=10.48),
        Coordinate(x=11.97, y=10.31),
        Coordinate(x=12.35, y=10.31),
        Coordinate(x=12.72, y=10.32),
        Coordinate(x=13.08, y=10.31),
        Coordinate(x=13.33, y=10.32),
        Coordinate(x=13.63, y=10.32),
        Coordinate(x=13.95, y=10.3),
        Coordinate(x=14.2, y=10.08),
        Coordinate(x=14.44, y=9.83),
        Coordinate(x=14.5, y=9.51),
        Coordinate(x=14.5, y=9.13),
        Coordinate(x=14.5, y=8.79),
        Coordinate(x=14.5, y=8.49),
        Coordinate(x=14.5, y=8.16),
        Coordinate(x=14.5, y=7.83),
        Coordinate(x=14.51, y=7.51),
        Coordinate(x=14.52, y=7.17),
        Coordinate(x=14.61, y=6.85),
        Coordinate(x=14.77, y=6.54),
        Coordinate(x=15.06, y=6.34),
        Coordinate(x=15.37, y=6.2),
        Coordinate(x=15.72, y=6.15),
        Coordinate(x=16.06, y=6.14),
        Coordinate(x=16.4, y=6.14),
        Coordinate(x=16.71, y=6.2),
        Coordinate(x=17.03, y=6.31),
        Coordinate(x=17.29, y=6.52),
        Coordinate(x=17.46, y=6.77),
        Coordinate(x=17.57, y=7.07),
        Coordinate(x=17.6, y=7.36),
        Coordinate(x=17.6, y=7.68),
        Coordinate(x=17.59, y=7.9),
        Coordinate(x=17.59, y=8.22),
        Coordinate(x=17.59, y=8.54),
        Coordinate(x=17.59, y=8.83),
        Coordinate(x=17.59, y=9.13),
        Coordinate(x=17.57, y=9.41),
        Coordinate(x=17.55, y=9.72),
        Coordinate(x=17.52, y=10.02),
        Coordinate(x=17.38, y=10.28),
        Coordinate(x=17.17, y=10.48),
        Coordinate(x=16.91, y=10.64),
        Coordinate(x=16.61, y=10.72),
        Coordinate(x=16.32, y=10.73),
        Coordinate(x=16.01, y=10.73),
        Coordinate(x=15.71, y=10.73),
        Coordinate(x=15.41, y=10.74),
        Coordinate(x=15.15, y=10.95),
        Coordinate(x=14.91, y=11.17),
        Coordinate(x=14.64, y=11.17),
        Coordinate(x=14.35, y=11.09),
        Coordinate(x=14.14, y=10.89),
        Coordinate(x=13.96, y=10.72),
        Coordinate(x=13.56, y=10.72),
        Coordinate(x=13.25, y=10.72),
        Coordinate(x=12.95, y=10.72),
        Coordinate(x=12.61, y=10.72),
        Coordinate(x=12.31, y=10.72),
        Coordinate(x=11.98, y=10.7),
        Coordinate(x=11.27, y=10.48),
        Coordinate(x=10.59, y=10.7),
        Coordinate(x=10.28, y=10.7),
        Coordinate(x=9.95, y=10.68),
        Coordinate(x=9.61, y=10.66),
        Coordinate(x=9.31, y=10.57),
        Coordinate(x=9.12, y=10.41),
        Coordinate(x=8.92, y=10.21),
        Coordinate(x=8.83, y=9.92),
        Coordinate(x=8.79, y=9.66),
        Coordinate(x=8.79, y=9.34),
        Coordinate(x=8.8, y=9.02),
        Coordinate(x=8.85, y=8.71),
        Coordinate(x=8.97, y=8.42),
        Coordinate(x=9.19, y=8.2),
        Coordinate(x=9.48, y=8.03),
        Coordinate(x=9.79, y=7.98),
        Coordinate(x=10.12, y=7.98),
        Coordinate(x=10.38, y=7.98),
        Coordinate(x=10.63, y=7.98),
        Coordinate(x=11.31, y=8.16),
        Coordinate(x=11.95, y=7.95),
        Coordinate(x=12.27, y=7.96),
        Coordinate(x=12.59, y=7.96),
        Coordinate(x=12.91, y=7.92),
        Coordinate(x=13.19, y=7.79),
        Coordinate(x=13.39, y=7.56),
        Coordinate(x=13.44, y=7.26),
        Coordinate(x=13.46, y=6.94),
        Coordinate(x=13.46, y=6.64),
        Coordinate(x=13.35, y=6.37),
        Coordinate(x=13.14, y=6.13),
        Coordinate(x=12.85, y=6.05),
        Coordinate(x=12.55, y=6.04),
        Coordinate(x=12.25, y=6.04),
        Coordinate(x=11.98, y=6.04),
        Coordinate(x=11.28, y=5.87),
        Coordinate(x=11.07, y=5.16),
        Coordinate(x=11.1, y=4.85),
        Coordinate(x=11.11, y=4.52),
        Coordinate(x=11.1, y=4.2),
        Coordinate(x=11.1, y=3.88),
        Coordinate(x=11.1, y=3.54),
        Coordinate(x=11.1, y=3.2),
        Coordinate(x=11.1, y=2.84),
        Coordinate(x=11.11, y=2.49),
        Coordinate(x=11.11, y=2.16),
        Coordinate(x=11.1, y=1.8),
        Coordinate(x=10.97, y=1.46),
        Coordinate(x=10.65, y=1.17),
        Coordinate(x=10.59, y=0.72),
        Coordinate(x=10.83, y=0.46),
        Coordinate(x=11.14, y=0.26),
        Coordinate(x=11.49, y=0.28),
        Coordinate(x=11.78, y=0.46),
        Coordinate(x=12.02, y=0.68),
        Coordinate(x=12.36, y=0.71),
        Coordinate(x=12.72, y=0.71),
        Coordinate(x=13.12, y=0.71),
        Coordinate(x=13.51, y=0.71),
        Coordinate(x=13.89, y=0.71),
        Coordinate(x=14.27, y=0.71),
        Coordinate(x=14.64, y=0.71),
        Coordinate(x=14.98, y=0.71),
        Coordinate(x=15.32, y=0.71),
        Coordinate(x=15.65, y=0.71),
        Coordinate(x=15.95, y=0.71),
        Coordinate(x=16.31, y=0.71),
        Coordinate(x=16.65, y=0.72),
        Coordinate(x=16.99, y=0.71),
        Coordinate(x=17.34, y=0.72),
    ]

    ws.send_message(Coordinates(track_coordinates), "/app/track/coordinates/create")

    # Start live coordinates after 10 seconds (same logic as in send_road_objects_spec)
    sleep(5)
    for coordinate in track_coordinates:
        sleep(1)
        ws.send_message(coordinate, "/app/coordinates/create")

def send_road_objects_spec():
    ws = StompWebsocketClient()
    i = 0
    x = 0
    y = 0
    while True:
        sleep(1)
        objs = []
        objs.append(RoadObject(id = 1, name=RoadObjectType.STOP_SIGN.value, x=0.0 + i * 0.1, y=0.0 + i * 0.1, heading=0.0))
        if i % 30 == 0:
            objs.append(RoadObject(id = 2,name=RoadObjectType.PARKING_SIGN.value, x=1.5 + i * 0.1, y=2.5 + i * 0.1, heading=90.0))
        payload = RoadObjects(objs)
        print(payload.to_json())
        ws.send_message(payload, "/app/road-objects/create")
        i += 1
 
 
        data = Coordinate(x, y)
        print(data.to_json())
        x += random.randint(1, 2) / 15
        x -= random.randint(0, 1) / random.randint(2, 150)
        y += random.randint(1, 4) / 15
 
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
 
    ws = StompWebsocketClient()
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
        "front left distance",
        "front right distance",
        "left distance",
        "right distance",
        "rear distance",
        "measured speed",
        "rotation"
    ]
 
    ws = StompWebsocketClient()
 
    while True:
        sleep(1)
        for e in lista:
            sleep(0.02)
            if e == "rotation":
                ws.send_message(Sensor(e, random.randint(0, 360)), "/app/sensors/create")
            else:
                ws.send_message(Sensor(e, random.randint(0, 90)), "/app/sensors/create")
 
def listen_data_spec():
    destination = "/topic/buttons/control"
    ws = StompWebsocketClient()
    ws.subscribe(destination, lambda x: print(x))
    print("operation started")
    i = 0
    while i < 10:
        i += 1
        sleep(1)
    print("operation done")
 
    ws.unsubscribe(destination)
 
 
def communication_to_bfmc_server():
    ws = StompWebsocketClient()
    logger = Logger(ws)
    client = TcpClient(logger, 8)
    client.subscribe("/GPS", lambda x: print(x))
 
    print("ready")
 
    try:
        # for i in range(10):
        #     print("sending")
            # client.send_position(10.0 + i, 20.0 + i)
            # client.send_rotation(45.0 * i)
            # client.send_speed(5.0 + i)
            # client.send_road_object(1, 10.0 + i, 20.0 + i)
            # print("sent")
            # sleep(1)
 
        # Keep the main thread alive
        while True:
            # print("wait")
            sleep(1)
 
    except KeyboardInterrupt:
        print("\nStopping client...")
        client.unsubscribe_from_location()
    finally:
        client.stop()

def semaphore_states_listener():
    ws = StompWebsocketClient()
    logger = Logger(ws)
    client = UdpClient(logger)
    client.subscribe("/semaphore_states", lambda x: print(x))
    while True:
        print("wait")
        sleep(1)
    """
    b'{"device": "semaphore", "id": 0, "state": "green", "x": 1, "y": 1}'
    b'{"device": "semaphore", "id": 1, "state": "red", "x": 2, "y": 2}'
    b'{"device": "semaphore", "id": 2, "state": "red", "x": 3, "y": 3}'
    b'{"device": "semaphore", "id": 3, "state": "yellow", "x": 4, "y": 4}'
    b'{"device": "car", "id": 0, "x": 2.12, "y": 13.73}'
    """
 
def udp_sniffer():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", 5007))

    print(f"Listening for UDP packets on 0.0.0.0:9000... (Press Ctrl+C to stop)")
    try:
        while True:
            data, addr = sock.recvfrom(4096)
            ip, src_port = addr
            print(f"\nReceived from {ip}:{src_port}")
            print(f"Data (bytes): {data}")
 
            # Try to print as UTF-8 text
            try:
                text = data.decode("utf-8")
                print(f"Data (utf-8): {text}")
            except UnicodeDecodeError:
                print("Data could not be decoded as UTF-8.")
    except KeyboardInterrupt:
        print("\nStopped listening.")
    finally:
        sock.close()
 
def logger_with_debug_spec():
    ws = StompWebsocketClient()
    logger = Logger(ws)
    logger.info("Hello, world!")

def test_semaphores_and_bosch_communication(target_device_id=0):
    """
    Tests semaphore receipt (stops after 10 messages) and then initiates
    Bosch server communication by sending telemetry and filtering incoming
    device data by a specific ID.
    """
    ws = StompWebsocketClient()
    logger = Logger(ws)
    
    # ==========================================
    # PART 1: Test Semaphores (Count 10 Messages)
    # ==========================================
    print("\n--- Phase 1: Starting Semaphore Test ---")
    udp_client = UdpClient(logger)
    
    state = {
        "message_count": 0,
        "done": False
    }

    def semaphore_callback(msg):
        print(f"[Semaphore Raw Received]: {msg}")
        state["message_count"] += 1
        
        if state["message_count"] >= 10:
            print(f"\nSuccessfully received {state['message_count']} messages. Terminating Phase 1...")
            state["done"] = True

    # Subscribe to the semaphore stream
    udp_client.subscribe("/semaphore_states", semaphore_callback)
    
    # Block main thread until 10 messages are handled
    while not state["done"]:
        sleep(0.5)
        
    # Stop the UDP client if it supports it, or let it transition
    udp_client.stop()

    # ==========================================
    # PART 2: Bosch Server Communication Test
    # ==========================================
    print(f"\n--- Phase 2: Starting Bosch Server Test (Target ID: {target_device_id}) ---")
    
    # Initialize the TCP client (using 2 as our mock car/client ID)
    tcp_client = TcpClient(logger, target_device_id)
    
    def bosch_callback(msg):
        try:
            # Decode bytes if necessary
            if isinstance(msg, bytes):
                msg = msg.decode("utf-8")
                
            data = json.loads(msg)
            
            # Filter and listen specifically for the target device ID
            if data.get("id") == target_device_id:
                print(f"**[TARGET DEVICE FOUND]** ID {target_device_id}: {data}")
            else:
                print(f"[Other Device Data] ID {data.get('id')}: {data}")
                
        except Exception as e:
            print(f"Error processing message: {e}")

    # Subscribe to the GPS or general tracking topic
    tcp_client.subscribe("/GPS", bosch_callback)
    print("Subscribed to /GPS topic.")
    
    # Simulate sending telemetry data to the server
    try:
        print("Sending tracking metrics to Bosch server...")
        tcp_client.send_position(12.34, 56.78)
        sleep(0.5)
        tcp_client.send_speed(25.5)
        sleep(0.5)
        tcp_client.send_rotation(180.0)
        
        print(f"\nTelemetry sent. Actively monitoring for Device ID {target_device_id}...")
        print("Press Ctrl+C to exit this test.")
        
        while True:
            sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping Bosch server communication test...")
    finally:
        tcp_client.stop()
 
if __name__ == "__main__":
    test_semaphores_and_bosch_communication(2)
