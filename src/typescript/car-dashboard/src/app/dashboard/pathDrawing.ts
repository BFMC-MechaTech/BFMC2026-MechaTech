'use client';

import { Coordinate } from "@/model/Coordinate";
import { deCasteljauIterative } from "./mapDrawing";
import type { MutableRefObject } from "react";

export function adjustPointToCanvas(
  point: Coordinate,
  last: Coordinate | undefined,
  canvas: HTMLCanvasElement
): Coordinate {
  const zero_px_by_x = 0;
  const zero_px_by_y = canvas.height;
  const lastCoord = last ?? { x: 0, y: 0 };
  return {
    x: zero_px_by_x + (point.x + canvas.width / 2 - lastCoord.x),
    y: zero_px_by_y - (point.y + canvas.height / 2 - lastCoord.y),
  };
}

export function adjustPathCoordinates(
  coordinates: Coordinate[],
  canvas: HTMLCanvasElement
): Coordinate[] {
  if (coordinates.length === 0) return [];
  const last = coordinates[coordinates.length - 1];
  return coordinates.map(({ x, y }) =>
    adjustPointToCanvas({ x, y }, last, canvas)
  );
}

export function computeDisplayedCoordinates(
  adjustedCoordinates: Coordinate[],
  previousDisplayedCoordinates: Coordinate[]
): Coordinate[] {
  if (adjustedCoordinates.length < 2) return previousDisplayedCoordinates;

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

export function drawPath(
  ctx: CanvasRenderingContext2D,
  displayedCoordinates: Coordinate[]
): void {
  if (displayedCoordinates.length < 2) return;
  ctx.strokeStyle = "red";
  ctx.lineWidth = 8;
  ctx.beginPath();
  displayedCoordinates.forEach(({ x, y }, index) => {
    index === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();
}

export function drawPathFrame(
  ctx: CanvasRenderingContext2D,
  canvas: HTMLCanvasElement,
  coordinates: Coordinate[],
  displayedCoordinatesRef: MutableRefObject<Coordinate[]>
): void {
  if (coordinates.length < 2) return;
  const adjusted = adjustPathCoordinates(coordinates, canvas);
  const updatedDisplayed = computeDisplayedCoordinates(adjusted, displayedCoordinatesRef.current);
  displayedCoordinatesRef.current = updatedDisplayed;
  drawPath(ctx, updatedDisplayed);
}
