'use client';

import React, { useEffect, useRef } from "react";
import { useStompClientContext } from "@/context/stompClientContext";

type ButtonControlProps = {
  enabled: boolean;
};

const ButtonControl: React.FC<ButtonControlProps> = ({ enabled }: ButtonControlProps) => {
  const stompClient = useStompClientContext()?.stompClient;
  const batchIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const activeKeysRef = useRef<Set<string>>(new Set());

  const ensureBatchInterval = () => {
    if (batchIntervalRef.current) return;
    if (!stompClient || !stompClient.connected) return;
    batchIntervalRef.current = setInterval(() => {
      if (activeKeysRef.current.size === 0) return;
      const keys = Array.from(activeKeysRef.current);
      stompClient.publish({
        destination: "/app/buttons/control",
        body: JSON.stringify({ keys }),
      });
      console.log("[ButtonControl] Sent control keys:", keys);
    }, 100);
  };

  const startKeyControl = (keyChar: "W" | "A" | "S" | "D") => {
    if (activeKeysRef.current.has(keyChar)) return;
    activeKeysRef.current.add(keyChar);
    ensureBatchInterval();
  };

  const stopKeyControl = (keyChar: "W" | "A" | "S" | "D") => {
    activeKeysRef.current.delete(keyChar);
  };

  const stopAllKeyControls = () => {
    if (batchIntervalRef.current) {
      clearInterval(batchIntervalRef.current);
      batchIntervalRef.current = null;
    }
    activeKeysRef.current.clear();
  };

  useEffect(() => {
    if (!enabled) {
      stopAllKeyControls();
      return;
    }

    const handleKeyDown = (e: KeyboardEvent) => {
      if (!stompClient || !stompClient.connected) return;
      const key = e.key?.toUpperCase();
      if (key === "W" || key === "A" || key === "S" || key === "D") {
        startKeyControl(key);
      }
    };

    const handleKeyUp = (e: KeyboardEvent) => {
      const key = e.key?.toUpperCase();
      if (key === "W" || key === "A" || key === "S" || key === "D") {
        stopKeyControl(key);
        if (activeKeysRef.current.size === 0 && batchIntervalRef.current) {
          clearInterval(batchIntervalRef.current);
          batchIntervalRef.current = null;
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    window.addEventListener("keyup", handleKeyUp);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      window.removeEventListener("keyup", handleKeyUp);
      stopAllKeyControls();
    };
  }, [enabled, stompClient]);

  return null;
};

export default ButtonControl;
