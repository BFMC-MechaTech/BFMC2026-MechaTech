import json
from time import time
from connectivity.server_communication.bosch_server_communication.udp_client import UdpClient


class SemaphoreTracker:
    EXPIRATION_THRESHOLD_SEC = 0.35
    SEMAPHORE_LOCATIONS = {
        # 0: (2.52, 4.85),
        1: (3.73, 4.01),
        2: (2.89, 2.81),
        3: (1.68, 3.65)
    }

    def __init__(self, logger):
        self.__semaphores_client = UdpClient(logger)
        self.__semaphores_client.subscribe("/semaphore_states", self.__updateState)
        self.__states = {}
 
    def getLightColor(self, curr_x, curr_y) -> tuple:
        if not self.__states:
            return (None, None)
        closest_id = self.__getClosestSemaphore(curr_x, curr_y)
        last_state, current_state, last_time = self.__states.get(closest_id, (None, None, 0))
        if time() - last_time > self.EXPIRATION_THRESHOLD_SEC:
            return (None, None)
        return (
            last_state.capitalize() if last_state else None,
            current_state.capitalize() if current_state else None
        )

    def __getClosestSemaphore(self, curr_x, curr_y):
        closest_id = None
        min_dist_sq = float('inf')
        for sem_id, (sem_x, sem_y) in self.SEMAPHORE_LOCATIONS.items():
            dist_sq = (curr_x - sem_x)**2 + (curr_y - sem_y)**2
            if dist_sq < min_dist_sq:
                min_dist_sq = dist_sq
                closest_id = sem_id
        return closest_id

    def __updateState(self, message):
        try:
            data = json.loads(message)
            if data.get("device") == "semaphore":
                sem_id = data["id"]
                prev_state = self.__states.get(sem_id, (None, None, 0))
                self.__states[sem_id] = (prev_state[1], data["state"], time())
        except (json.JSONDecodeError, KeyError):
            pass

    def stop(self):
        self.__semaphores_client.unsubscribe("/semaphore_states")
        self.__semaphores_client.stop()