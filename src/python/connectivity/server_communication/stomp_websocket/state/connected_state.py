from connectivity.server_communication.stomp_websocket.state.client_state import ClientState
from connectivity.server_communication.stomp_websocket.command import StompCommand
from connectivity.server_communication.stomp_websocket.stomp_message_preparer.image_preparer import ImagePreparer
from connectivity.server_communication.stomp_websocket.stomp_message_preparer.frame_creator import StompFrameCreator


class ConnectedState(ClientState):
    def send_message(self, message, destination):
        data = message.to_json()
        self._send(
            StompCommand.SEND,
            {
                "destination": destination,
                "content-type": self.JSON_CONTENT_TYPE,
                "content-length": len(data)
            },
            data
        )

    def send_image(self, frame, destination):
        blur = ImagePreparer.resize_for_send(frame)
        encoded = ImagePreparer.convert_image_to_bytes_with_webp(blur)

        frame = StompFrameCreator.create_frame(
            StompCommand.SEND.name,
            {
                "destination": destination,
                "content-type": self.BINARY_CONTENT_TYPE,
                "content-length": len(encoded)
            },
            encoded
        )
        self._sender.send(frame)

    def subscribe(self, destination, callback):
        self._subscription_manager.subscribe(destination, callback)
        subscription_id = self._subscription_manager.get_id_by_topic(destination)
        self._send(
            StompCommand.SUBSCRIBE,
            {
                "id": subscription_id,
                "destination": destination,
                "ack": "auto"
            }
        )

    def unsubscribe(self, destination):
        subscription_id = self._subscription_manager.get_id_by_topic(destination)
        self._send(StompCommand.UNSUBSCRIBE, {"id": subscription_id})
        self._subscription_manager.remove_subscription(destination)

    def disconnect(self):
        self._send(
            StompCommand.DISCONNECT,
            {"receipt": 77, "role": "car"}
        )
        self._stop_threads()
        self._websocket.close()
