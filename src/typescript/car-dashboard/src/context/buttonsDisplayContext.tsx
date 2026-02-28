"use client";

import React, { createContext, useContext, useState } from "react";

export type ButtonMode = "IDLE" | "RUNNING" | "PAUSED";

interface ButtonsDisplayContextType {
  mode: ButtonMode;
  setMode: React.Dispatch<React.SetStateAction<ButtonMode>>;
  showPostStartStop: boolean;
  setShowPostStartStop: React.Dispatch<React.SetStateAction<boolean>>;
}

const ButtonsDisplayContext = createContext<ButtonsDisplayContextType | undefined>(undefined);

export const ButtonsDisplayProvider = ({ children }: { children: React.ReactNode }) => {
  const [mode, setMode] = useState<ButtonMode>("IDLE");
  const [showPostStartStop, setShowPostStartStop] = useState<boolean>(false);

  return (
    <ButtonsDisplayContext.Provider
      value={{ mode, setMode, showPostStartStop, setShowPostStartStop }}
    >
      {children}
    </ButtonsDisplayContext.Provider>
  );
};

export const useButtonsDisplayContext = (): ButtonsDisplayContextType => {
  const context = useContext(ButtonsDisplayContext);
  if (!context) {
    throw new Error("useButtonsDisplayContext must be used within a ButtonsDisplayProvider");
  }
  return context;
};
