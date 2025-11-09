from connectivity.common.thread_worker import ThreadWorker


class TcpListener(ThreadWorker):
    def __init__(self, tcp_socker, subscription_manager):
        self.__tcp_socker = tcp_socker
        self.__subscription_manager = subscription_manager
        super().__init__()

    def stop(self):
        self.__tcp_socker.close()
        self._stop_thread()

    def _thread_loop(self):
        while self._is_thread_running():
            data = self.__tcp_socker.recv(4096)
            self.__subscription_manager.publish("/GPS", data)
