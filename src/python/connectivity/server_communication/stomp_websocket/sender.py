from queue import Queue

from connectivity.common.thread_worker import ThreadWorker


class StompWebsocketSender(ThreadWorker):
    def __init__(self, websocket):
        self.__websocket = websocket
        self.__message_queue = Queue()
        super().__init__()

    def add_message_for_sending(self, message_frame):
        self.__message_queue.put_nowait(message_frame)

    def _thread_loop(self):
        while self._is_thread_running():
            self.send(self.__message_queue.get())

    def stop(self):
        self._stop_thread()

    def send(self, message):
        self.__websocket.send(message)
