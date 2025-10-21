"use client";

import { createContext, useContext, useState } from "react";

interface MapContextType {
  triggerUpdate: boolean;
  updateCanvas: (value: boolean) => void;
};

const mapContext = createContext<MapContextType | undefined>(undefined);

export const useMapContext = () => {
  const context = useContext(mapContext);
  if (!context) throw new Error("useMapContext must be used within a MapProvider");
  return context;
};

export const MapProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [triggerUpdate, setTriggerUpdate] = useState<boolean>(false);

  const updateCanvas = (value: boolean) => {
    setTriggerUpdate(value);
  };

  return (
    <mapContext.Provider value={{ triggerUpdate, updateCanvas }}>
      {children}
    </mapContext.Provider>
  );
};
