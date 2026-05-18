from auxiliary.ManualControl import ManualController, ControlKeys
from auxiliary.SemaphoreTracking import SemaphoreTracker
from localization.KinematicModel import KinematicModel
from localization.PositionCorrection import PositionCorrector
from localization.SpeedOptimization import SpeedOptimizer
from perception.FrameFactory import FrameFactory
from perception.FrameAugmentation import Augmentator
from perception.lane_tracking.LaneTracking import LaneTracker
from perception.stop_line_tracking.StopLineTracking import StopLineDetector
from perception.roundabout_exits_tracking.ExitsTracking import ExitsTracker
from perception.object_detection.ObjectDetectionProcessor import ObjectDetectionProcessor
from connectivity.serial_communication.SerialCommunicator import SerialCommunicator
from connectivity.server_communication.bosch_server_communication.tcp_client import TcpClient
from connectivity.server_communication.domain.coordinates import Coordinates
from connectivity.server_communication.domain.coordinate import Coordinate
from connectivity.logger.logger import Logger
from threading import Lock
from time import sleep
import sys


class ControlBase:
    CONTROL_LOOP_PER = 0.025
    __INSTANCE = None

    def __new__(cls):
        if not cls.__INSTANCE:
            cls.__INSTANCE = super().__new__(cls)
            cls.__INSTANCE.__initialized = False
        return cls.__INSTANCE

    def __init__(self):
        if self.__initialized:
            return
        self.__initialized = True
        self.__button_signal = "STOP"
        self.__control_keys = []

        self.__control_process_lock = Lock()
        self.__is_overtake_process = False
        self.__is_parking_zone = False
        self.__is_parking_procedure = False
        self.first_parking_detect = False

    def initialize(self, client, uart_port, device_id):
        self.logger = Logger(client)
        self.camera = FrameFactory(self.logger, client)
        self.nucleo = SerialCommunicator(uart_port, self.logger)
        self.manual_controller = ManualController(self, self.logger)
        self.machine = KinematicModel(self.nucleo, self.logger)
        self.corrector = PositionCorrector(self.machine, self.logger)
        self.optimizer = SpeedOptimizer(self.nucleo, self.corrector, self.logger)
        self.lane_tracker = LaneTracker(self.camera.getLaneROIShape(),
                                        self.camera.getLaneROI(),
                                        self.logger)
        self.stop_detector = StopLineDetector(self.camera.getLaneROIShape(),
                                              self.camera.getLaneROI(),
                                              self.logger)
        self.object_detector = ObjectDetectionProcessor(self.camera, self.logger,
                                                        self.nucleo, self.lane_tracker)
        self.exits_tracker = ExitsTracker(self.camera.getLaneROIShape(), self.logger)
        self.augmentator = Augmentator(self.camera, self.object_detector, self.logger)
        self.semaphore_tracker = SemaphoreTracker(self.logger)
        self.traffic_server_client = TcpClient(self.logger, device_id)
        self.dashboard_client = client

    def call_exit_handler(self):
        self.machine.stopStateMachine()
        self.corrector.stopCorrection()
        self.nucleo.closeConnection()
        self.object_detector.stop()
        self.augmentator.stop()
        self.camera.release()
        self.traffic_server_client.stop()
        self.semaphore_tracker.stop()
        sys.exit()

    def set_button_signal(self, value):
        button_signal = value.get("mode", None)
        if button_signal is not None:
            self.__button_signal = button_signal
        else:
            self.logger.error("Missing 'mode' in value: %s", value)

    def is_stop_signal(self):
        return self.__button_signal == "STOP"

    def is_start_signal(self):
        return self.__button_signal == "START"

    def is_pause_signal(self):
        return self.__button_signal == "PAUSE"

    def send_route_coordinates(self, coordinates):
        route = [Coordinate(x=x, y=y) for x, y in coordinates]
        self.dashboard_client.send_message(
            Coordinates(route), 
            "/app/track/coordinates/create"
        )

    def set_control_signal(self, value):
        control_signal = value.get("keys", [])
        for key in control_signal:
            with self.__control_process_lock:
                if key == "W":
                    self.__control_keys.append(ControlKeys.FORWARD)
                elif key == "A":
                    self.__control_keys.append(ControlKeys.LEFT)
                elif key == "S":
                    self.__control_keys.append(ControlKeys.BACKWARD)
                elif key == "D":
                    self.__control_keys.append(ControlKeys.RIGHT)
            sleep(self.CONTROL_LOOP_PER)
            with self.__control_process_lock:
                self.__control_keys = []

    def manual_control_loop(self):
        self.manual_controller.enableManualControl()
        while self.is_pause_signal():
            with self.__control_process_lock:
                control_keys = self.__control_keys.copy()
            self.manual_controller.updateCommands(control_keys)
            if self.is_stop_signal():
                self.call_exit_handler()
            sleep(self.CONTROL_LOOP_PER)
        self.manual_controller.enableAutonomousNavigation()

    def isParkingZone(self) -> bool:
        return self.__is_parking_zone

    def setParkingZone(self, is_parking_zone):
        self.__is_parking_zone = is_parking_zone
        self.first_parking_detect = is_parking_zone

    def isParkingProcedure(self) -> bool:
        return self.__is_parking_procedure

    def setParkingProcedure(self, is_parking_procedure):
        self.__is_parking_procedure = is_parking_procedure

    def isOvertakeProcess(self) -> bool:
        return self.__is_overtake_process

    def setOvertakeProcess(self, is_overtake_process):
        self.__is_overtake_process = is_overtake_process