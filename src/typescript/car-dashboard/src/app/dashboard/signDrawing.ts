'use client';

import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";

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

export function prepareRoadObjectsToDraw(
  roadObjects: RoadObject[],
  canvas: HTMLCanvasElement,
  last: Coordinate | undefined,
  images: Map<string, HTMLImageElement>,
  iconSize: number = 32
): Array<{ img: HTMLImageElement; x: number; y: number; size: number }> {
  const prepared: Array<{ img: HTMLImageElement; x: number; y: number; size: number }> = [];
  for (const obj of roadObjects) {
    const img = images.get(obj.name);
    if (!img || !img.complete) continue;
    const adjusted = adjustPointToCanvas({ x: obj.x, y: obj.y }, last, canvas);
    prepared.push({ img, x: adjusted.x, y: adjusted.y, size: iconSize });
  }
  return prepared;
}

export function drawRoadObjects(
  ctx: CanvasRenderingContext2D,
  prepared: Array<{ img: HTMLImageElement; x: number; y: number; size: number }>
): void {
  for (const { img, x, y, size } of prepared) {
    ctx.drawImage(img, x - size / 2, y - size / 2, size, size);
  }
}

export function drawSignsFrame(
  ctx: CanvasRenderingContext2D,
  canvas: HTMLCanvasElement,
  coordinates: Coordinate[],
  roadObjects: RoadObject[],
  images: Map<string, HTMLImageElement>,
  iconSize: number = 32
): void {
  const last = coordinates[coordinates.length - 1];
  const prepared = prepareRoadObjectsToDraw(
    roadObjects,
    canvas,
    last,
    images,
    iconSize
  );
  drawRoadObjects(ctx, prepared);
}


