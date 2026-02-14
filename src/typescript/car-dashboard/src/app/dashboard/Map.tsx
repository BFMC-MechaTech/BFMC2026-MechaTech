'use client';

import { useMapContext } from "@/context/mapContext";
import useCenterCanvasResizeAlignment from "@/useLayout/useCenterCanvasResizeAlignment";
import { useRef, type FC } from "react";
import { MAP_SCALE } from "@/constant/MapConstants";
import CarSprite from "./CarSprite";
import { useImageSize } from "@/hooks/useImageSize";
import { useTrackBackgroundShift } from "@/hooks/useTrackBackgroundShift";
import { useMapCanvasRenderer } from "@/hooks/useMapCanvasRenderer";

interface MapProps {
  sensorsData?: Map<string, string>;
}

const MapDisplay: FC<MapProps> = ({ sensorsData }: MapProps) => {
  const { coordinates, trackCoordinates, roadObjects, roadObjectImagesRef } = useMapContext();

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const canvasCenter = useCenterCanvasResizeAlignment(canvasRef);
  const imageSize = useImageSize("/track1.png");
  const backgroundShift = useTrackBackgroundShift(coordinates, imageSize, canvasCenter, MAP_SCALE);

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
            backgroundImage: "url('/track1.png')",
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
