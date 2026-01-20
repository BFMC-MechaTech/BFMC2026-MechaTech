import random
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
    track_coordinates = []

    # Initial batch to test drawing of the green track
    x = 0
    y = 0
    for _ in range(40):
        x += random.randint(0, 10) / 50
        y += random.randint(0, 10) / 50
        track_coordinates.append(Coordinate(x = x, y = y))
    print(track_coordinates)
    ws.send_message(Coordinates(track_coordinates), "/app/track/coordinates/create")

    # Start live coordinates after 10 seconds (same logic as in send_road_objects_spec)
    sleep(10)
    x = 0
    y = 0
    while True:
        sleep(0.1)
        data = Coordinate(x, y, 0)
        print(data.to_json())
        x += random.randint(1, 2) / 15
        x -= random.randint(0, 1) / random.randint(2, 150)
        y += random.randint(1, 4) / 15

        ws.send_message(data, "/app/coordinates/create")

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
 
 
        data = Coordinate(x, y, 0)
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
    client = TcpClient(None)
    client.subscribe("/GPS", lambda x: print(x))
 
    print("ready")
 
    try:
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
        client.stop()
 
def udp_sniffer():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", 9001))
 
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
 
if __name__ == "__main__":
    send_road_objects_spec()
