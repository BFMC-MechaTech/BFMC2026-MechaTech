"use client"

import config from "@/config";
import { Client } from "@stomp/stompjs";
import { createContext, useContext, useEffect, useState } from "react";
import { v4 as uuidv4 } from 'uuid';

interface StompClientContextProps {
  stompClient: Client | null;
  sessionId: string | null;
};

const createdStompClientContext = createContext<StompClientContextProps | undefined>(undefined);

export const useStompClientContext = () => {
  const context = useContext(createdStompClientContext);
  if (!context) throw new Error("useStompClientContext must be used within a StompClientProvider");
  return context;
};

export const StompClientProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [stompClient, setStompClient] = useState<Client | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    if (stompClient !== null) {
      console.log("Already connected!")
      return
    }
    const sessionId = uuidv4();
    const client = new Client({
      brokerURL: `ws://${config.BACKEND_DOMAIN}:8080/ws`,
      connectHeaders: {
        "session-id": sessionId,
        "role": "user",
      }
    });

    setSessionId(sessionId);

    client.onConnect = function (frame) {
      console.log("Connected: " + frame);
      setStompClient(client);
    };

    client.onStompError = function (frame) {
      console.log("Stomp Error: " + frame);
    };

    client.onWebSocketError = function (frame) {
      console.log("WS Error: " + frame);
    };

    client.onDisconnect = () => console.log("WebSocket Closed");

    client.activate();

    return () => {
      if (client.active) {
        client.deactivate();
        console.log("WebSocket disconnected.");
      }
    };
  }, []);

  return (
    <createdStompClientContext.Provider value={{ stompClient, sessionId }}>
      {children}
    </createdStompClientContext.Provider>
  );
};
