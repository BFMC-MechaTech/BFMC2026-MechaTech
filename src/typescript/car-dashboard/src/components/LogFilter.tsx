"use client"

import config from "@/config";
import React, { useEffect } from "react";
import ToggleButton from "./ToggleButton";
import { useStompClientContext } from "@/context/stompClientContext";
import { LogLevelType } from "@/constant/LogConstant";

interface LogLevelToggleProp {
  levels: string[];
  setLevels: (levels: string[]) => void;
};

const LogLevelToggle: React.FC<LogLevelToggleProp> = ({ levels, setLevels }) => {
  const sessionId = useStompClientContext()?.sessionId;

  useEffect(() => {
    const fetchLogLevels = async () => {
      if (!sessionId) return;
  
      try {
        const response = await fetch(`http://${config.BACKEND_DOMAIN}:8080/user-session/${sessionId}/log-filters`);
        if (!response.ok) throw new Error("Failed to fetch log filters");
        const data = await response.json();
        if (data.levels) {
          setLevels(data.levels);
        }
      } catch (error) {
        console.error("Error fetching log levels:", error);
      }
    };

    fetchLogLevels();
  }, [sessionId]);

  const toggleLevel = (level: string) => {
    const updatedLevels = levels.includes(level)
      ? levels.filter((l) => l !== level)
      : [...levels, level];
    
    sendLogFilter(updatedLevels);
    setLevels(updatedLevels);
  };
  
  const sendLogFilter = async (updatedLevels: string[]) => {
    try {
      await fetch(`http://${config.BACKEND_DOMAIN}:8080/user-session/${sessionId}/log-filters`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ levels: updatedLevels }),
      });
    } catch (error) {
      console.error("Error sending log levels:", error);
    }
  };

  return (
    <div className="flex justify-center items-center">
      <ToggleButton label="Info" value={levels.includes(LogLevelType.INFO)} onToggle={() => toggleLevel(LogLevelType.INFO)} />
      <ToggleButton label="Debug" value={levels.includes(LogLevelType.DEBUG)} onToggle={() => toggleLevel(LogLevelType.DEBUG)} />
      <ToggleButton label="Warn" value={levels.includes(LogLevelType.WARN)} onToggle={() => toggleLevel(LogLevelType.WARN)} />
      <ToggleButton label="Error" value={levels.includes(LogLevelType.ERROR)} onToggle={() => toggleLevel(LogLevelType.ERROR)} />
    </div>
  );
};

export default LogLevelToggle;
