'use client';

import { useCallback, useEffect, useRef, useState, type MutableRefObject } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Coordinate } from "@/model/Coordinate";
import { Coordinates as CoordinatesPayload } from "@/model/Coordinates";
import { RoadObject } from "@/model/RoadObject";
import { RoadObjects } from "@/model/RoadObjects";
import { MAP_SCALE, METER_TO_PIXELS } from "@/constant/MapConstants";

type UseMapDataResult = {
  coordinates: Coordinate[];
  trackCoordinates: Coordinate[];
  roadObjects: RoadObject[];
  roadObjectImagesRef: MutableRefObject<Map<string, HTMLImageElement>>;
  reset: () => void;
};

function getDistanceBetweenPoints(x1: number, y1: number, x2: number, y2: number): number {
    return Math.hypot(x2 - x1, y2 - y1);
}

export function useMapData(resetSignal: boolean): UseMapDataResult {
  const [coordinates, setCoordinates] = useState<Coordinate[]>([]);
  const [trackCoordinates, setTrackCoordinates] = useState<Coordinate[]>([]);
  const [roadObjects, setRoadObjects] = useState<RoadObject[]>([]);
  const roadObjectImagesRef = useRef<Map<string, HTMLImageElement>>(new Map());

  const reset = useCallback(() => {
    setCoordinates([]);
    setTrackCoordinates([]);
    setRoadObjects([]);
  }, []);

  useEffect(() => {
    reset();
  }, [resetSignal]);

  useSubscribeToTopic("/topic/coordinates", (message) => {
    const { x, y } = JSON.parse(message.body);
    const newCoordinate: Coordinate = {
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
    };
    setCoordinates((previousCoordinates: Coordinate[]) => {
      if (previousCoordinates.length <= 2) return [...previousCoordinates, newCoordinate];

      const previousCoordinate = previousCoordinates[previousCoordinates.length - 2];
      const currentCoordinate = previousCoordinates[previousCoordinates.length - 1];
      const distanceBetweenPreviousAndNew = getDistanceBetweenPoints(
        previousCoordinate.x,
        previousCoordinate.y,
        newCoordinate.x,
        newCoordinate.y
      );
      const distanceBetweenCurrentAndNew = getDistanceBetweenPoints(
        currentCoordinate.x,
        currentCoordinate.y,
        newCoordinate.x,
        newCoordinate.y
      );
      if (distanceBetweenPreviousAndNew < distanceBetweenCurrentAndNew) {
        return previousCoordinates;
      }

      return [...previousCoordinates, newCoordinate];
    });
  });

  useSubscribeToTopic("/topic/track/coordinates", (message) => {
    const payload = JSON.parse(message.body) as CoordinatesPayload;
    const normalized = (payload.coordinates ?? []).map(({ x, y }) => ({
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
    }));
    setTrackCoordinates(normalized);
  });

  useSubscribeToTopic("/topic/road-objects", (message) => {
    const payload = JSON.parse(message.body) as RoadObjects;
    const normalized: RoadObject[] = payload.roadObjects.map(({ id, name, x, y, heading }) => ({
      id: Number(id),
      name,
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
      heading: Number(heading ?? 0),
    }));

    setRoadObjects((prev: RoadObject[]) => {
      const byId = new Map<number, RoadObject>();
      for (const obj of prev) byId.set(obj.id, obj);
      for (const obj of normalized) byId.set(obj.id, obj);
      return Array.from(byId.values());
    });

    for (const { name } of normalized) {
      if (!roadObjectImagesRef.current.has(name)) {
        const img = new Image();
        img.onload = () => {
          setRoadObjects((prev: RoadObject[]) => [...prev]);
        };
        img.onerror = () => console.error("Missing road object icon:", name);
        img.src = `/road-objects/${name}.png`;
        roadObjectImagesRef.current.set(name, img);
      }
    }
  });

  return { coordinates, trackCoordinates, roadObjects, roadObjectImagesRef, reset };
}
