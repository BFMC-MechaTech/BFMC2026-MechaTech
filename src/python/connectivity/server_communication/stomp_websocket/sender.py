from threading import Thread
from queue import Queue


class StompWebsocketSender:
    def __init__(self, websocket):
        self.__websocket = websocket
        self.__message_queue = Queue()
        self.__running = True
        self.__sender_thread = Thread(target=self.__send_loop, daemon=True)
        self.__sender_thread.start()

    def add_message_for_sending(self, message_frame):
        self.__message_queue.put_nowait(message_frame)

    def __send_loop(self):
        while self.__running:
            self.send(self.__message_queue.get())

    def stop(self):
        self.__running = False
        self.__sender_thread.join()

    def send(self, message):
        self.__websocket.send(message)
