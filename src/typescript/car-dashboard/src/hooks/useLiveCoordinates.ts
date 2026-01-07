import { useEffect, useState } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Coordinate } from "@/model/Coordinate";
import { METER_TO_PIXELS, MAP_SCALE } from "@/constant/MapConstants";

function getDistanceBetweenPoints(x1: number, y1: number, x2: number, y2: number): number {
  return Math.hypot(x2 - x1, y2 - y1);
}

export function useLiveCoordinates() {
  const [coordinates, setCoordinates] = useState<Coordinate[]>([]);

  useEffect(() => {
    setCoordinates([]);
  }, []);

  useSubscribeToTopic("/topic/coordinates", (message) => {
    const { x, y } = JSON.parse(message.body);
    const newCoordinate: Coordinate = {
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
    };

    setCoordinates((previousCoordinates) => {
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

  return { coordinates };
}
