"use client"

import LogLevelToggle from "@/components/LogFilter";
import LogsHandler from "./LogsHandler";
import { useState } from "react";
import { LogLevelType } from "@/constant/LogConstant";

export default function Logs() {
  const [levels, setLevels] = useState<string[]>([
    LogLevelType.INFO,
    LogLevelType.DEBUG,
    LogLevelType.WARN,
    LogLevelType.ERROR
  ]);

  return (
    <main className="flex flex-col items-center gap-2 px-36 py-4 max-h-[33rem]">
      <LogLevelToggle levels={levels} setLevels={setLevels} />
      <LogsHandler className="bg-opacity-50 w-full h-screen bg-black" levels={levels} />
    </main>
  );
}