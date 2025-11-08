from threading import Thread

class ThreadWorker:
    def __init__(self):
        self.__running = True
        self.__thread = Thread(target=self._thread_loop, daemon=True)
        self.__thread.start()
    
    def _thread_loop(self):
        raise Exception("Not implemented")

    def _stop_thread(self):
        self.__running = False
        self.__thread.join()

    def _is_thread_running(self):
        return self.__running
