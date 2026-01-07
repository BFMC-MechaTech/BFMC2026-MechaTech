'use client';

import { useMapContext } from "@/context/mapContext";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { RoadObjects } from "@/model/RoadObjects";
import useCenterCanvasResizeAlignment from "@/useLayout/useCenterCanvasResizeAlignment";
import React, { useState, useRef, useEffect, useCallback } from "react";

interface MapProps {
  sensorsData?: Map<string, string>;
}

const METER_TO_PIXELS = 1 / 472
const MAP_SCALE = 1 / 3.5

const MapDisplay: React.FC<MapProps> = ({ sensorsData }: MapProps) => {
  const { triggerUpdate, updateCanvas } = useMapContext();

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const roadObjectImagesRef = useRef<Map<string, HTMLImageElement>>(new Map());

  const [imageSize, setImageSize] = useState({ width: 0, height: 0 });
  const [backgroundShift, setBackgroundShift] = useState<Coordinate | null>(null);
  const [coordinates, setCoordinates] = useState<Coordinate[]>([]);
  const [displayedCoordinates, setDisplayedCoordinates] = useState<Coordinate[]>([]);
  const [roadObjects, setRoadObjects] = useState<RoadObject[]>([]);

  const canvasCenter = useCenterCanvasResizeAlignment(canvasRef);

  useEffect(() => {
    setCoordinates([]);
    setDisplayedCoordinates([]);
    setRoadObjects([]);
    updateCanvas(false);
  }, [triggerUpdate]);

  useSubscribeToTopic("/topic/coordinates", (message) => {
    const { x, y } = JSON.parse(message.body);
    const newCoordinate: Coordinate = {
      x: x / METER_TO_PIXELS * MAP_SCALE,
      y: y / METER_TO_PIXELS * MAP_SCALE
    }
    setCoordinates((previousCoordinates: Coordinate[]) => {
      if (coordinates.length <= 2) return [...previousCoordinates, newCoordinate];

      var previousCoordinate = previousCoordinates[previousCoordinates.length - 2];
      var currentCoordinate = previousCoordinates[previousCoordinates.length - 1];
      var distanceBetweenPreviousAndNew = getDistanceBetweenPoints(
        previousCoordinate.x, previousCoordinate.y,
        newCoordinate.x, newCoordinate.y
      );
      var distanceBetweenCurrentAndNew = getDistanceBetweenPoints(
        currentCoordinate.x, currentCoordinate.y,
        newCoordinate.x,  newCoordinate.y
      );
      if (distanceBetweenPreviousAndNew < distanceBetweenCurrentAndNew) {
        return previousCoordinates;
      }

      return [...previousCoordinates, newCoordinate];
    });
  });

  useSubscribeToTopic("/topic/road-object", (message) => {
    const payload = JSON.parse(message.body) as RoadObjects;
    const normalized: RoadObject[] = payload.roadObjects.map(({ name, x, y }) => ({
      name,
      x: x / METER_TO_PIXELS * MAP_SCALE,
      y: y / METER_TO_PIXELS * MAP_SCALE
    }));

    setRoadObjects((prev: RoadObject[]) => [...prev, ...normalized]);

    for (const { name } of normalized) {
      if (!roadObjectImagesRef.current.has(name)) {
        const img = new Image();
        img.onload = () => {
          // trigger a re-draw when the image is ready
          setRoadObjects((prev: RoadObject[]) => [...prev]);
        };
        img.src = `/road-objects/${name}.png`;
        roadObjectImagesRef.current.set(name, img);
      }
    }
  });

  function getDistanceBetweenPoints(x1: number, y1: number, x2: number, y2: number): number {
    return Math.hypot(x2 - x1, y2 - y1);
  }

  useEffect(() => {
    const img = new Image();
    img.src = "/track.png";
    img.onload = () => {  
      setImageSize({ width: Math.floor(img.width), height: Math.floor(img.height)});
    };
  }, []);

  const drawPath = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx || coordinates.length < 2) return;

    const zero_px_by_x = 0;
    const zero_px_by_y = canvas.height;

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "red";
    ctx.lineWidth = 8;

    const adjustedCoordinates = coordinates.map(({ x, y }) => ({
      x: zero_px_by_x + (x + canvas.width / 2 - coordinates[coordinates.length - 1].x),
      y: zero_px_by_y - (y + canvas.height / 2 - coordinates[coordinates.length - 1].y),
    }));

    const steps = 10 * Math.min(coordinates.length, 100);
    const newDisplayCoordinates: Coordinate[] = [];

    for (let i = 0; i < steps; i++) {
      const t = i / steps;
      const coordinate = deCasteljauIterative(adjustedCoordinates.slice(Math.max(-100, -coordinates.length)), t);
      newDisplayCoordinates.push(coordinate);
    }

    const temp = displayedCoordinates.map(({ x, y }) => ({
      x: x - (canvas.width / 2 - newDisplayCoordinates[newDisplayCoordinates.length - steps].x),
      y: y - (canvas.height / 2 - newDisplayCoordinates[newDisplayCoordinates.length - steps].y),
    }));

    const updatedDisplayedCoordinates = [...temp.slice(0, -steps), ...newDisplayCoordinates];
    setDisplayedCoordinates(updatedDisplayedCoordinates);

    ctx.beginPath();
    updatedDisplayedCoordinates.forEach(({ x, y }, index) => {
      index === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    })
    ctx.stroke();

    drawRoadObjects(ctx, canvas);
  }, [coordinates, canvasCenter]);

  const drawRoadObjects = (ctx: CanvasRenderingContext2D, canvas: HTMLCanvasElement) => {
    if (roadObjects.length === 0) return;
    const last = coordinates[coordinates.length - 1] ?? { x: 0, y: 0 };
    const zero_px_by_x = 0;
    const zero_px_by_y = canvas.height;
    const ICON_SIZE = 32;
    for (const obj of roadObjects) {
      const img = roadObjectImagesRef.current.get(obj.name);
      if (!img || !img.complete) continue;
      const adjustedX = zero_px_by_x + (obj.x + canvas.width / 2 - last.x);
      const adjustedY = zero_px_by_y - (obj.y + canvas.height / 2 - last.y);
      ctx.drawImage(img, adjustedX - ICON_SIZE / 2, adjustedY - ICON_SIZE / 2, ICON_SIZE, ICON_SIZE);
    }
  }

  function deCasteljauIterative(points: Coordinate[], t: number) {
    let temp = points.map(p => ({ ...p }));
  
    for (let k = 1; k < points.length; k++) {
      for (let i = 0; i < points.length - k; i++) {
        temp[i].x = (1 - t) * temp[i].x + t * temp[i + 1].x;
        temp[i].y = (1 - t) * temp[i].y + t * temp[i + 1].y;
      }
    }
  
    return temp[0];
  }

  useEffect(() => {
    drawPath();
  }, [coordinates, canvasCenter, roadObjects]);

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
