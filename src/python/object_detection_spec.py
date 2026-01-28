from perception.FrameFactory import FrameFactory
import cv2
from ultralytics import YOLO
from connectivity.logger.logger import Logger
from connectivity.server_communication.stomp_websocket.client import StompWebsocketClient

client = StompWebsocketClient("192.168.1.69")
logger = Logger(client)

camera = FrameFactory(logger, client)
trt_model = YOLO("src/python/perception/object_detection/best.engine", 'detect')

while True:
    frame = camera.generateFullFrame()
    results = trt_model.predict(frame)
    for result in results:
        frame = result.plot()
        for box in result.boxes:
            class_name = result.names[int(box.cls[0])]

    cv2.imshow('Frame', frame)
    if cv2.waitKey(1) == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()