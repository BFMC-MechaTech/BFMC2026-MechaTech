'use client';

import { Coordinate } from "@/model/Coordinate";
import { adjustPointToCanvas } from "./map.utils";

function adjustPathCoordinates(
  coordinates: Coordinate[],
  width: number,
  height: number
): Coordinate[] {
  const last = coordinates[coordinates.length - 1];
  return coordinates.map(({ x, y }) =>
    adjustPointToCanvas({ x, y }, last, width, height)
  );
}

function deCasteljauIterative(points: Coordinate[], t: number): Coordinate {
  let temp = points.map(p => ({ ...p }));
  for (let k = 1; k < points.length; k++) {
    for (let i = 0; i < points.length - k; i++) {
      temp[i].x = (1 - t) * temp[i].x + t * temp[i + 1].x;
      temp[i].y = (1 - t) * temp[i].y + t * temp[i + 1].y;
    }
  }
  return temp[0];
}

export function computeDisplayedCoordinates(
  coordinates: Coordinate[],
  width: number,
  height: number,
  previousDisplayedCoordinates: Coordinate[]
): Coordinate[] {
  const adjustedCoordinates = adjustPathCoordinates(coordinates, width, height);

  const steps = 10 * Math.min(adjustedCoordinates.length, 100);
  const newDisplayCoordinates: Coordinate[] = [];

  for (let i = 0; i < steps; i++) {
    const t = i / steps;
    const coordinate = deCasteljauIterative(
      adjustedCoordinates.slice(Math.max(-100, -adjustedCoordinates.length)),
      t
    );
    newDisplayCoordinates.push(coordinate);
  }

  const temp = previousDisplayedCoordinates.map(({ x, y }) => ({
    x: x - (adjustedCoordinates[adjustedCoordinates.length - 1].x - newDisplayCoordinates[newDisplayCoordinates.length - steps].x),
    y: y - (adjustedCoordinates[adjustedCoordinates.length - 1].y - newDisplayCoordinates[newDisplayCoordinates.length - steps].y),
  }));

  return [...temp.slice(0, -steps), ...newDisplayCoordinates];
}
