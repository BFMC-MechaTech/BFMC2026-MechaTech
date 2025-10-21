from threading import Lock


class StompWebsocketSubscriptionManager:
    def __init__(self):
        self.__lock = Lock()
        self.__subscriptions = {}

    def add_subscription(self, destination):
        with self.__lock:
            new_id = max(self.__subscriptions.keys(), default=0) + 1
            self.__subscriptions[new_id] = {"destination": destination, "messages": []}

    def remove_subscription(self, subscription_id):
        with self.__lock:
            self.__subscriptions.pop(subscription_id)

    def get_subscription_id_by_destination(self, destination):
        with self.__lock:
            for subscription_id, data in self.__subscriptions.items():
                if data["destination"] == destination:
                    return subscription_id

    def add_data_to_subscription(self, subscription_id, data):
        with self.__lock:
            self.__subscriptions[subscription_id]["messages"].append(data)

    def get_data_from_subscription(self, subscription_id):
        with self.__lock:
            try:
                return self.__subscriptions[subscription_id]["messages"][-1]
            except IndexError:
                print("List is empty!")

    def get_all_data_from_subscription(self, subscription_id):
        with self.__lock:
            return self.__subscriptions[subscription_id]["messages"]
