"use client";
import { useTimer } from "@/context/timerContext";
import { Orbitron } from "next/font/google";
import React from "react";

const orbitron = Orbitron({ subsets: ["latin"], weight: "500" });

const Timer: React.FC = () => {
  const { elapsed } = useTimer();

  const formatTime = (totalSeconds: number): string => {
    const mins = Math.floor(totalSeconds / 60);
    const secs = totalSeconds % 60;
    const padded = (num: number) => num.toString().padStart(2, "0");
    return `${padded(mins)}:${padded(secs)}`;
  };

  return (
    <div className={`relative text-2xl text-white ${orbitron.className}`} style={{ minWidth: "4.5ch" }}>
      <span>{formatTime(elapsed)}</span>
    </div>
  );
};

export default Timer;
