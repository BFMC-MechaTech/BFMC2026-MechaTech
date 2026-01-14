'use client';

import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { adjustPointToCanvas } from "./map.utils";

export function prepareRoadObjectsToDraw(
  roadObjects: RoadObject[],
  width: number,
  height: number,
  last: Coordinate,
  images: Map<string, HTMLImageElement>,
  iconSize: number = 32
): Array<{ img: HTMLImageElement; x: number; y: number; size: number }> {
  const prepared: Array<{ img: HTMLImageElement; x: number; y: number; size: number }> = [];
  for (const obj of roadObjects) {
    const img = images.get(obj.name);
    if (!img || !img.complete) continue;
    const adjusted = adjustPointToCanvas({ x: obj.x, y: obj.y }, last, width, height);
    prepared.push({ img, x: adjusted.x, y: adjusted.y, size: iconSize });
  }
  return prepared;
}
