import { Coordinate } from "@/model/Coordinate";

export function adjustPointToCanvas(
  point: Coordinate,
  last: Coordinate,
  width: number,
  height: number
): Coordinate {
  const zero_px_by_x = 0;
  const zero_px_by_y = height;
  const lastCoord = last;
  return {
    x: zero_px_by_x + (point.x + width / 2 - lastCoord.x),
    y: zero_px_by_y - (point.y + height / 2 - lastCoord.y),
  };
}

export function getDistanceBetweenPoints(x1: number, y1: number, x2: number, y2: number): number {
  return Math.hypot(x2 - x1, y2 - y1);
}

export function isWithinRadius(car: Coordinate, waypoint: Coordinate, radius: number): boolean {
  return getDistanceBetweenPoints(car.x, car.y, waypoint.x, waypoint.y) <= radius;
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

export function getBezierCurvePointsDeCasteljau(
  controlPoints: Coordinate[],
  steps: number
): Coordinate[] {
  if (controlPoints.length < 2) return [];
  const nSteps = Math.max(8, steps);
  const points: Coordinate[] = [];
  for (let i = 0; i <= nSteps; i++) {
    const t = i / nSteps;
    points.push(deCasteljauIterative(controlPoints, t));
  }
  return points;
}

function catmullRomPoint(p0: Coordinate, p1: Coordinate, p2: Coordinate, p3: Coordinate, t: number): Coordinate {
  const t2 = t * t;
  const t3 = t2 * t;
  return {
    x: 0.5 * (
      (2 * p1.x) +
      (-p0.x + p2.x) * t +
      (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 +
      (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3
    ),
    y: 0.5 * (
      (2 * p1.y) +
      (-p0.y + p2.y) * t +
      (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 +
      (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3
    ),
  };
}

export function getCatmullRomCurvePoints(
  points: Coordinate[],
  totalSamples: number
): Coordinate[] {
  if (points.length < 2) return [];

  const samplesPerSegment = totalSamples / (points.length - 1);

  const pts: Coordinate[] = [
    points[0],
    ...points,
    points[points.length - 1],
  ];

  const out: Coordinate[] = [];
  out.push({ x: points[0].x, y: points[0].y });

  for (let i = 0; i < points.length - 1; i++) {
    const p0 = pts[i];
    const p1 = pts[i + 1];
    const p2 = pts[i + 2];
    const p3 = pts[i + 3];

    for (let s = 1; s <= samplesPerSegment; s++) {
      const t = s / samplesPerSegment;
      const p = catmullRomPoint(p0, p1, p2, p3, t);
      out.push(p);
    }
  }

  return out;
}

export function getLimitedValue(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

export function norm(v: Coordinate): Coordinate {
  const len = Math.hypot(v.x, v.y);
  if (len === 0) return { x: 0, y: 0 };
  return { x: v.x / len, y: v.y / len };
}
