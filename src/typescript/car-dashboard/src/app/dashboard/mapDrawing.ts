'use client';

import { Coordinate } from "@/model/Coordinate";

export function deCasteljauIterative(points: Coordinate[], t: number): Coordinate {
  let temp = points.map(p => ({ ...p }));
  for (let k = 1; k < points.length; k++) {
    for (let i = 0; i < points.length - k; i++) {
      temp[i].x = (1 - t) * temp[i].x + t * temp[i + 1].x;
      temp[i].y = (1 - t) * temp[i].y + t * temp[i + 1].y;
    }
  }
  return temp[0];
}

export function getDistanceBetweenPoints(x1: number, y1: number, x2: number, y2: number): number {
    return Math.hypot(x2 - x1, y2 - y1);
}
