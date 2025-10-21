"use client";

import React, { useState } from "react";
import CurcularButton from "@/components/CurcularButton";
import { useMapContext } from "@/context/mapContext";
import { useStompClientContext } from "@/context/stompClientContext";
import { useTimer } from "@/context/timerContext";

interface ButtonsDisplayProps {
  className?: string;
};

const ButtonsDisplay: React.FC<ButtonsDisplayProps> = ({ className }) => {
  const stompClient = useStompClientContext()?.stompClient;
  const [isRunning, setIsRunning] = useState(false);
  const { updateCanvas } = useMapContext();
  const { start, stop } = useTimer();

  const handleButtonClick = (mode: "START" | "STOP") => {
    if (stompClient && stompClient.connected) {
      stompClient.publish({
        destination: "/app/buttons/create",
        body: JSON.stringify({ mode }),
      });
      console.log(`Action "${mode}" sent.`);

      setIsRunning(mode === "START");
    } else {
      console.error("WebSocket is not connected.");
    }
  };

  return (
    <div className={className}>
      <CurcularButton
        className={`w-[100px] h-[100px] bg-[#73A292] absolute transition-all duration-300 ${isRunning ? "opacity-0 scale-90 pointer-events-none" : "opacity-100 scale-100"}`}
        onClick={() => {
          handleButtonClick("START");
          updateCanvas(true);
          start()
        }}
        title="START"
      />
      <CurcularButton
        className={`w-20 h-20 bg-[#D32F2F] absolute transition-all duration-300 ${isRunning ? "opacity-100 scale-100" : "opacity-0 scale-90 pointer-events-none"}`}
        onClick={() => {
          handleButtonClick("STOP")
          stop()
        }}
        title="STOP"
      />
    </div>
  );
};

export default ButtonsDisplay;
