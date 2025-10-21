"use client";

import config from "@/config";
import { useStompClientContext } from "@/context/stompClientContext";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Log } from "@/model/Log";
import React, { useEffect, useRef, useState } from "react";

interface LogsHandlerProps {
  className?: string;
  levels: string[];
};

const LogsHandler: React.FC<LogsHandlerProps> = ({ className, levels }) => {
  const sessionId = useStompClientContext()?.sessionId;
  const [logs, setLogs] = useState<Log[]>([]);
  const [expandedLogIndices, setExpandedLogIndices] = useState<number[]>([]);
  const logsEndRef = useRef<HTMLDivElement | null>(null);

  useSubscribeToTopic(`/user/${sessionId}/topic/logs`, (message) => {
    let parsedMessage: Log;
    try {
      parsedMessage = JSON.parse(message.body);
      // console.log(message.body);
    } catch (e) {
      console.error('Failed to parse JSON:', e);
    }

    setLogs((prevLogs) => [...prevLogs, parsedMessage]);
  });

  const formatFullLogEntry = (log: Log): string => {
    const stackPath = log.fullStackPath ? log.fullStackPath.join("\n") : "";
  
    return `${log.timestamp} : ${log.level} : [${log.threadName}] : ${log.message}\n${stackPath}`;
  };

  const formatLogEntry = (log: Log) => {
    return `${log.level} : [${log.fullStackPath[0]}] : ${log.message}`;
  };

  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [logs]);

  useEffect(() => {
    const fetchLogs = async () => {
      if (!sessionId) return;
      
      try {
        await new Promise((resolve) => setTimeout(resolve, 100));

        const response = await fetch(`http://${config.BACKEND_DOMAIN}:8080/logs/history?sessionId=${sessionId}`);
        if (!response.ok) throw new Error("Failed to fetch logs");
        const data = await response.json();
        setLogs(data?.logs);
      } catch (error) {
        console.error("Error fetching logs:", error);
      }
    };

    fetchLogs();
  }, [sessionId, levels]);

  const handleLogClick = (index: number) => {
    setExpandedLogIndices((prev) =>
      prev.includes(index) ? prev.filter((i) => i !== index) : [...prev, index]
    );
  };

  return (
    <div className={`bg-gray-800 text-white rounded-[20px] ${className} overflow-auto p-4`}>
      {logs.length > 0 ? (
        <div>
          {logs.map((log, index) => (
            <div key={index}>
              <pre className="cursor-pointer hover:underline" onClick={() => handleLogClick(index)}>
                {formatLogEntry(log)}
              </pre>
              {expandedLogIndices.includes(index) && (
                <div className="py-2 rounded-md">
                  <pre>{formatFullLogEntry(log)}</pre>
                </div>
              )}
            </div>
          ))}
          <div ref={logsEndRef}></div>
        </div>
      ) : (
        <p>Loading logs...</p>
      )}
    </div>
  );
};

export default LogsHandler;
