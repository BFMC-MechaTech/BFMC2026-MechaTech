from connectivity.common.thread_worker import ThreadWorker


class UdpListener(ThreadWorker):
    def __init__(self, udp_socket, subscription_manager, logger):
        self.__logger = logger
        self.__udp_socket = udp_socket
        self.__subscription_manager = subscription_manager
        super().__init__()

    def stop(self):
        self.__udp_socket.close()
        self._stop_thread()

    def _thread_loop(self):
        while self._is_thread_running():
            try:
                data = self.__udp_socket.recv(4096)
                self.__subscription_manager.publish("/semaphore_states", data)
            except Exception:
                self.__logger.warn('Silent Semaphores server')
                return