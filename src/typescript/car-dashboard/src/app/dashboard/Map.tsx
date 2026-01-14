'use client';

import { useMapContext } from "@/context/mapContext";
import { Coordinate } from "@/model/Coordinate";
import useCenterCanvasResizeAlignment from "@/useLayout/useCenterCanvasResizeAlignment";
import React, { useState, useRef, useEffect, useCallback } from "react";
import { computeDisplayedCoordinates } from "./pathDrawing.utils";
import { prepareRoadObjectsToDraw } from "./signDrawing.utils";
import { MAP_SCALE } from "@/constant/MapConstants";
import { useMapData } from "@/hooks/useMapData";
import CarSprite from "./CarSprite";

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
    if (coordinates.length >= 2) {
      const updatedDisplayed = computeDisplayedCoordinates(coordinates, canvas.width, canvas.height, displayedCoordinatesRef.current);
      displayedCoordinatesRef.current = updatedDisplayed;
      
      ctx.strokeStyle = "red";
      ctx.lineWidth = 8;
      ctx.beginPath();
      updatedDisplayed.forEach(({ x, y }, idx) => {
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }

    const last = coordinates[coordinates.length - 1] ?? { x: 0, y: 0 };
    const placements = prepareRoadObjectsToDraw(
      roadObjects,
      canvas.width,
      canvas.height,
      last,
      roadObjectImagesRef.current,
      32
    );
    for (const { img, x, y, size } of placements) {
      ctx.drawImage(img, x - size / 2, y - size / 2, size, size);
    }
  }, [coordinates, canvasCenter, roadObjects]);

  useEffect(() => {
    drawFrame();
  }, [coordinates, canvasCenter, roadObjects, drawFrame]);

  const calculateBackgroundShift = () => {
    const zero_px_by_y = -imageSize.height * MAP_SCALE + canvasCenter.height;
    const zero_px_by_x = canvasCenter.width;

    const newShift = {
      x: -(coordinates[coordinates.length - 1].x - zero_px_by_x),
      y: zero_px_by_y + coordinates[coordinates.length - 1].y,
    };

    setBackgroundShift(newShift);
  }

  useEffect(() => {
    if (coordinates.length >= 2) calculateBackgroundShift();
  }, [coordinates, imageSize, canvasCenter]);

  const alignPositionOfTrackWithCanvasCenter = () => {
    if (backgroundShift) return backgroundShift;
    
    const zero_px_by_y = -imageSize.height * MAP_SCALE + canvasCenter.height;
    const zero_px_by_x = canvasCenter.width;
    return { x: zero_px_by_x, y: zero_px_by_y };
  };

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

        <CarSprite sensorsData={sensorsData} />
      </div>
    </div>
  );
};

export default MapDisplay;
