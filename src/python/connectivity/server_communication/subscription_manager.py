from connectivity.server_communication.domain.subscription import Subscription
import uuid


class SubscriptionManager:
    def __init__(self):
        self.__subscriptions = {}
        
    def subscribe(self, topic, callback):
        self.__subscriptions[topic] = Subscription(
            uuid.uuid4(),
            topic,
            callback
        )

    def publish(self, topic, message):
        self.__subscriptions.get(topic).callback(message)

    def get_id_by_topic(self, topic):
        return self.__subscriptions.get(topic).id
    
    def remove_subscription(self, topic):
        self.__subscriptions.pop(topic)
