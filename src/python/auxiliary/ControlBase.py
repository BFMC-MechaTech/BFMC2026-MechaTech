from auxiliary.ManualControl import ManualController, ControlKeys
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
        self.first_parking_detect = False

    def initialize(self, client, uart_port):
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
        self.traffic_server_client = TcpClient(self.logger)
        self.dashboard_client = client

    def call_exit_handler(self):
        self.machine.stopStateMachine()
        self.corrector.stopCorrection()
        self.nucleo.closeConnection()
        self.object_detector.stop()
        self.augmentator.stop()
        self.camera.release()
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

    def send_route_coordinates(self):
        qualification_route = [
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
        self.dashboard_client.send_message(Coordinates(qualification_route), "/app/track/coordinates/create")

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

    def isOvertakeProcess(self) -> bool:
        return self.__is_overtake_process

    def setOvertakeProcess(self, is_overtake_process):
        self.__is_overtake_process = is_overtake_process