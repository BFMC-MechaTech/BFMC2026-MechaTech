'use client';

import { useEffect, useMemo, useState } from "react";
import { Coordinate } from "@/model/Coordinate";
import { CanvasCenter } from "@/model/CanvasCenter";

export function useTrackBackgroundShift(
  coordinates: Coordinate[],
  imageSize: { width: number; height: number },
  canvasCenter: CanvasCenter,
  mapScale: number
) {
  const [backgroundShift, setBackgroundShift] = useState<Coordinate | null>(null); // { x: -100, y: -900 } for default for track1

  useEffect(() => {
    if (coordinates.length < 2) return;
    const zero_px_by_y = -imageSize.height * mapScale + canvasCenter.height;
    const zero_px_by_x = canvasCenter.width;

    const newShift = {
      x: -(coordinates[coordinates.length - 1].x - zero_px_by_x),
      y: zero_px_by_y + coordinates[coordinates.length - 1].y,
    };

    setBackgroundShift(newShift);
  }, [coordinates, imageSize, canvasCenter, mapScale]);

  return useMemo(() => {
    if (backgroundShift) return backgroundShift;
    const zero_px_by_y = -imageSize.height * mapScale + canvasCenter.height;
    const zero_px_by_x = canvasCenter.width;
    return { x: zero_px_by_x, y: zero_px_by_y };
  }, [backgroundShift, imageSize, canvasCenter, mapScale]);
}
