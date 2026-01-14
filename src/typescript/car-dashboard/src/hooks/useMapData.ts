'use client';

import { useCallback, useEffect, useRef, useState, type MutableRefObject } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { RoadObjects } from "@/model/RoadObjects";
import { MAP_SCALE, METER_TO_PIXELS } from "@/constant/MapConstants";

type UseMapDataResult = {
  coordinates: Coordinate[];
  roadObjects: RoadObject[];
  roadObjectImagesRef: MutableRefObject<Map<string, HTMLImageElement>>;
  reset: () => void;
};

function getDistanceBetweenPoints(x1: number, y1: number, x2: number, y2: number): number {
    return Math.hypot(x2 - x1, y2 - y1);
}

export function useMapData(resetSignal: boolean): UseMapDataResult {
  const [coordinates, setCoordinates] = useState<Coordinate[]>([]);
  const [roadObjects, setRoadObjects] = useState<RoadObject[]>([]);
  const roadObjectImagesRef = useRef<Map<string, HTMLImageElement>>(new Map());
  const roadObjectsTimeoutRef = useRef<number | null>(null);

  const reset = useCallback(() => {
    setCoordinates([]);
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

  useSubscribeToTopic("/topic/road-objects", (message) => {
    const payload = JSON.parse(message.body) as RoadObjects;
    const normalized: RoadObject[] = payload.roadObjects.map(({ name, x, y }) => ({
      name,
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
    }));

    setRoadObjects((prev: RoadObject[]) => {
      const combined = [...prev, ...normalized];
      const byName = new Map<string, RoadObject[]>();
      for (const obj of combined) {
        const list = byName.get(obj.name) ?? [];
        list.push(obj);
        if (list.length > 3) {
          list.shift();
        }
        byName.set(obj.name, list);
      }
      return Array.from(byName.values()).flat();
    });

    if (roadObjectsTimeoutRef.current !== null) {
      clearTimeout(roadObjectsTimeoutRef.current);
    }
    roadObjectsTimeoutRef.current = window.setTimeout(() => {
      setRoadObjects([]);
      roadObjectsTimeoutRef.current = null;
    }, 3000);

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

  useEffect(() => {
    return () => {
      if (roadObjectsTimeoutRef.current !== null) {
        clearTimeout(roadObjectsTimeoutRef.current);
      }
    };
  }, []);

  return { coordinates, roadObjects, roadObjectImagesRef, reset };
}
