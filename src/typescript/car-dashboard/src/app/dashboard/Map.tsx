'use client';

import { useMapContext } from "@/context/mapContext";
import { Coordinate } from "@/model/Coordinate";
import useCenterCanvasResizeAlignment from "@/useLayout/useCenterCanvasResizeAlignment";
import React, { useState, useRef, useEffect, useCallback } from "react";
import { drawPathFrame } from "./pathDrawing";
import {
  drawSignsFrame,
} from "./signDrawing";
import { MAP_SCALE } from "@/constant/MapConstants";
import { useMapData } from "@/hooks/useMapData";

interface MapProps {
  sensorsData?: Map<string, string>;
}

const MapDisplay: React.FC<MapProps> = ({ sensorsData }: MapProps) => {
  const { triggerUpdate, updateCanvas } = useMapContext();

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [imageSize, setImageSize] = useState({ width: 0, height: 0 });
  const [backgroundShift, setBackgroundShift] = useState<Coordinate | null>(null);
  const displayedCoordinatesRef = useRef<Coordinate[]>([]);
  const { coordinates, roadObjects, roadObjectImagesRef, reset } = useMapData(triggerUpdate);

  const canvasCenter = useCenterCanvasResizeAlignment(canvasRef);

  useEffect(() => {
    reset();
    updateCanvas(false);
  }, [triggerUpdate]);

  useEffect(() => {
    const img = new Image();
    img.src = "/track.png";
    img.onload = () => {  
      setImageSize({ width: Math.floor(img.width), height: Math.floor(img.height)});
    };
  }, []);

  const drawFrame = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    drawPathFrame(ctx, canvas.width, canvas.height, coordinates, displayedCoordinatesRef);
    drawSignsFrame(ctx, canvas.width, canvas.height, coordinates, roadObjects, roadObjectImagesRef.current, 32);
  }, [coordinates, canvasCenter, roadObjects]);

  useEffect(() => {
    drawFrame();
  }, [coordinates, canvasCenter, roadObjects, drawFrame]);

  useEffect(() => {
    if (coordinates.length >= 2) {
      const zero_px_by_y = -imageSize.height * MAP_SCALE + canvasCenter.height;
      const zero_px_by_x = canvasCenter.width;
  
      const newShift = {
        x: -(coordinates[coordinates.length - 1].x - zero_px_by_x),
        y: zero_px_by_y + coordinates[coordinates.length - 1].y,
      };
  
      setBackgroundShift(newShift);
    }
  }, [coordinates, imageSize, canvasCenter]);

  const alignPositionOfTrackWithCanvasCenter = () => {
    const zero_px_by_y = -imageSize.height * MAP_SCALE + canvasCenter.height;
    const zero_px_by_x = canvasCenter.width;
  
    return backgroundShift ?? { x: zero_px_by_x, y: zero_px_by_y };
  };

  const alignCarOrientationAngle = () => {
    const relativeAngle = Number(sensorsData?.get("relative angle") ?? 0);
    const direction = Number(sensorsData?.get("direction") ?? 0);
    const orientationAngle = relativeAngle + 90 * direction
    return (orientationAngle + 180) % 360 - 180;
  }

  return (
    <div className="flex items-center justify-center aspect-square h-full">
      <div className="relative w-full h-full overflow-hidden bg-black">
        <canvas
          ref={canvasRef}
          className="pointer-events-none w-full h-full bg-no-repeat"
          style={{
            backgroundImage: "url('/track.png')",
            backgroundPosition: `${alignPositionOfTrackWithCanvasCenter().x}px ${alignPositionOfTrackWithCanvasCenter().y}px`,
            backgroundSize: `${imageSize.width * MAP_SCALE}px ${imageSize.height * MAP_SCALE}px`,
          }}
        />

        <img
          src="/car_sensors1.png"
          alt="sensor-point"
          className="absolute top-1/2 left-1/2 w-[60px] h-[60px] object-contain"
          style={{
            transform: `translate(-50%, -50%) rotate(${alignCarOrientationAngle()}deg)`,
          }}
        />
      </div>
    </div>
  );
};

export default MapDisplay;
