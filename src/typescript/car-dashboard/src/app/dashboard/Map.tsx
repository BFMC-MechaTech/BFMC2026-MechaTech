'use client';

import { useMapContext } from "@/context/mapContext";
import useCenterCanvasResizeAlignment from "@/useLayout/useCenterCanvasResizeAlignment";
import React, { useRef, useEffect } from "react";
import { MAP_SCALE } from "@/constant/MapConstants";
import { useMapData } from "@/hooks/useMapData";
import CarSprite from "./CarSprite";
import { useImageSize } from "@/hooks/useImageSize";
import { useTrackBackgroundShift } from "@/hooks/useTrackBackgroundShift";
import { useMapCanvasRenderer } from "@/hooks/useMapCanvasRenderer";

interface MapProps {
  sensorsData?: Map<string, string>;
}

const MapDisplay: React.FC<MapProps> = ({ sensorsData }: MapProps) => {
  const { triggerUpdate, updateCanvas } = useMapContext();

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const { coordinates, trackCoordinates, roadObjects, roadObjectImagesRef, reset } = useMapData(triggerUpdate);

  const canvasCenter = useCenterCanvasResizeAlignment(canvasRef);
  const imageSize = useImageSize("/track.png");
  const backgroundShift = useTrackBackgroundShift(coordinates, imageSize, canvasCenter, MAP_SCALE);

  useEffect(() => {
    reset();
    updateCanvas(false);
  }, [triggerUpdate]);

  useMapCanvasRenderer({
    canvasRef,
    coordinates,
    trackCoordinates,
    roadObjects,
    roadObjectImagesRef,
    iconSize: 32,
  });

  return (
    <div className="flex items-center justify-center aspect-square h-full">
      <div className="relative w-full h-full overflow-hidden bg-black">
        <canvas
          ref={canvasRef}
          className="pointer-events-none w-full h-full bg-no-repeat"
          style={{
            backgroundImage: "url('/track.png')",
            backgroundPosition: `${backgroundShift.x}px ${backgroundShift.y}px`,
            backgroundSize: `${imageSize.width * MAP_SCALE}px ${imageSize.height * MAP_SCALE}px`,
          }}
        />

        <CarSprite sensorsData={sensorsData} />
      </div>
    </div>
  );
};

export default MapDisplay;
