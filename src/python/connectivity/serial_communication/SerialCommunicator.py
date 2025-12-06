import serial
import threading
from enum import Enum
from time import sleep
from functools import reduce


class ControlModes(Enum):
    MANUAL = 0
    LINEAR = 1
    LANE_PID = 2
    HEADING_PID = 3
    RESET_PID = 4

class BeepingModes(Enum):
    IDLE = 0
    OFF = 1
    SHORT = 2
    LONG = 3

class CommandMetrics(Enum):
    STEERING_ERROR = 0
    SPEED_SETPOINT = 1
    CONTROL_MODE = 2
    BEEPER_STATE = 3


class SerialCommunicator:
    BAUDRATE = 460800
    TIMEOUT = 0.01

    def __init__(self, port, logger):
        self.__port = port
        self.__logger = logger
        self.__command_data = [0 for _ in range(4)]
        self.__command_data[CommandMetrics.CONTROL_MODE.value] = ControlModes.LANE_PID.value
        self.__receive_lock = threading.Lock()
        self.__send_lock = threading.Lock()
        self.__invokeCommunication()
        self.__logger.debug('Embedded platform connected')

        self.__receiver_thread = threading.Thread(target=self.__receiveLoop, daemon=True)
        self.__running = True
        self.__received_data = {
            "applied steering": 0,
            "measured speed": 0,
            "relative angle": 0,
            "direction": 0,
            "battery level": 0,
            "front left distance": 0,
            "front right distance": 0,
            "left distance": 0,
            "right distance": 0,
            "rear distance": 0,
            "upper distance": 0
        }

    def restartNVIC(self):
        self.__ser.write("reset;".encode())
        self.__ser.close(), sleep(1.25)
        self.__invokeCommunication()
        self.__logger.debug('Embedded platform NVIC restart')

    def sendCommand(self, steering_error=None):
        with self.__send_lock:
            if steering_error is not None:
                self.__command_data[CommandMetrics.STEERING_ERROR.value] = steering_error
            self.__command_data = [max(min(value, 100), -100) for value in self.__command_data]
            message = ','.join(map(str, self.__command_data)) + ';'
            self.__command_data[CommandMetrics.BEEPER_STATE.value] = BeepingModes.IDLE.value
        self.__ser.write(message.encode())

    def toggleControlReset(self):
        self.__logger.debug('Control reset toggled')
        with self.__send_lock:
            prev_mode = self.__command_data[CommandMetrics.CONTROL_MODE.value]
            self.__command_data[CommandMetrics.CONTROL_MODE.value] = ControlModes.RESET_PID.value
            self.sendCommand()
            self.__command_data[CommandMetrics.CONTROL_MODE.value] = prev_mode

    def setBeep(self, beeping_mode: BeepingModes=BeepingModes.SHORT):
        if beeping_mode is BeepingModes.IDLE: return
        self.__logger.info(f'Beeper toggled: {beeping_mode.name} beep')
        with self.__send_lock:
            self.__command_data[CommandMetrics.BEEPER_STATE.value] = beeping_mode.value

    def setSpeedSetpoint(self, speed_setpoint):
        with self.__send_lock:
            self.__command_data[CommandMetrics.SPEED_SETPOINT.value] = speed_setpoint

    def getSpeedSetpoint(self) -> int:
        with self.__send_lock:
            return self.__command_data[CommandMetrics.SPEED_SETPOINT.value]

    def setControlMode(self, control_mode: ControlModes):
        if control_mode is ControlModes.RESET_PID:
            self.toggleControlReset()
            return
        self.__logger.debug(f'Control mode: {control_mode.name}')
        with self.__send_lock:
            self.__command_data[CommandMetrics.CONTROL_MODE.value] = control_mode.value

    def getControlMode(self) -> ControlModes:
        with self.__send_lock:
            return self.__command_data[CommandMetrics.CONTROL_MODE.value]

    def startReceiving(self):
        self.__logger.debug('Reading receiving thread started')
        self.__receiver_thread.start()

    def getReadings(self, keys=None) -> dict|int|list:
        with self.__receive_lock:
            if keys is None:
                return self.__received_data

            if isinstance(keys, str):
                return self.__received_data.get(keys)

            if isinstance(keys, list):
                return [self.__received_data.get(key) for key in keys]

    def closeConnection(self):
        self.__command_data = [0 for _ in range(len(self.__command_data))]
        self.sendCommand()
        self.__stopReceivingThread()
        self.__ser.close()
        self.__logger.debug('Embedded platform disconnected')

    def __receiveLoop(self):
        while self.__running:
            readings = self.__receiveReadings()
            if readings is not None:
                with self.__receive_lock:
                    for label, value in zip(self.__received_data, readings):
                        self.__received_data[label] = value

    def __receiveReadings(self) -> list:
        if self.__ser.in_waiting:
            try:
                data = self.__ser.read_until(b';').decode().strip(';')
                nums = [int(x) for x in data.split(',')]
                if len(nums) == len(self.__received_data) + 1:
                    values, checksum = nums[:-1], nums[-1]
                    if checksum == reduce(lambda a,b: a ^ (b & 0xFF), values, 0):
                        return values
            except ValueError:
                return None
        return None

    def __invokeCommunication(self):
        self.__ser = serial.Serial(self.__port, self.BAUDRATE, timeout=self.TIMEOUT)
        self.sendCommand(), sleep(0.025)
        self.sendCommand()

    def __stopReceivingThread(self):
        self.__running = False
        self.__receiver_thread.join()