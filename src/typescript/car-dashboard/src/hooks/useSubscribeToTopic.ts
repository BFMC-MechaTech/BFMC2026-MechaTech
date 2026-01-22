import { useStompClientContext } from "@/context/stompClientContext";
import { useCallback, useEffect, useRef } from "react";

export const useSubscribeToTopic = (topic: string, handleMessage: (message: any) => void) => {
  const stompClient = useStompClientContext()?.stompClient;
  const subscription = useRef<any>(null);

  const stableHandleMessage = useCallback(handleMessage, [handleMessage]);

  useEffect(() => {
    if (!stompClient || !stompClient.connected) return;

    if (subscription.current) {
      subscription.current.unsubscribe();
    }

    console.log(`Subscribing to: ${topic}`);
    subscription.current = stompClient.subscribe(topic, stableHandleMessage);

    return () => {
      if (subscription.current) {
        console.log(`Unsubscribing from: ${topic}`);
        subscription.current.unsubscribe();
      }
    };
  }, [stompClient, topic]);
};
