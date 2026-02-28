"use client";

import React from "react";
import { useMapContext } from "@/context/mapContext";
import { useStompClientContext } from "@/context/stompClientContext";
import { useTimer } from "@/context/timerContext";
import { useButtonsDisplayContext } from "@/context/buttonsDisplayContext";
import ButtonControl from "./ButtonControl";
import PillActionButton from "./PillActionButton";

interface ButtonsDisplayProps {
  className?: string;
};

const ButtonsDisplay: React.FC<ButtonsDisplayProps> = ({ className }: ButtonsDisplayProps) => {
  const stompClient = useStompClientContext()?.stompClient;
  const { mode, setMode, showPostStartStop, setShowPostStartStop } = useButtonsDisplayContext();
  const { updateCanvas } = useMapContext();
  const { start, pause, resume, stop } = useTimer();

  const handleButtonClick = (nextMode: "START" | "PAUSE" | "STOP") => {
    if (!stompClient || !stompClient.connected) {
      console.error("WebSocket is not connected.");
      return;
    }

    if (nextMode === "START") setMode("RUNNING");
    if (nextMode === "PAUSE") setMode("PAUSED");
    if (nextMode === "STOP") {
      setMode("IDLE");
      stop();
    }
    
    stompClient.publish({
      destination: "/app/buttons/create",
      body: JSON.stringify({ mode: nextMode }),
    });
    console.log(`Action "${nextMode}" sent.`);
  };

  return (
    <div className={className}>
      <ButtonControl enabled={mode === "PAUSED"} />
      {mode === "IDLE" && (
        <div className="relative w-[130px] h-[50px] flex items-center justify-center m-2">
          <PillActionButton
            fillClassName="bg-[#73A292]"
            onClick={() => {
              handleButtonClick("START");
              updateCanvas(true);
              start();
              setShowPostStartStop(true);
            }}
            title="START"
          />
        </div>
      )}
      {mode === "PAUSED" && (
        <div className="relative w-[130px] h-[50px] flex items-center justify-center m-2">
          <PillActionButton
            fillClassName="bg-[#73A292]"
            onClick={() => {
              handleButtonClick("START");
              resume();
            }}
            title="RESUME"
          />
        </div>
      )}
      {mode === "RUNNING" && (
        <div className="relative w-[130px] h-[50px] flex items-center justify-center m-2">
          <PillActionButton
            fillClassName="bg-[#D25B5B]"
            onClick={() => {
              handleButtonClick("PAUSE");
              pause();
            }}
            title="PAUSE"
          />
        </div>
      )}
      {showPostStartStop && (
        <div className="relative w-[130px] h-[50px] flex items-center justify-center m-2">
          <PillActionButton
            fillClassName="bg-[#D25B5B]"
            onClick={() => {
              handleButtonClick("STOP");
              setShowPostStartStop(false);
            }}
            title="STOP"
          />
        </div>
      )}
    </div>
  );
};

export default ButtonsDisplay;
