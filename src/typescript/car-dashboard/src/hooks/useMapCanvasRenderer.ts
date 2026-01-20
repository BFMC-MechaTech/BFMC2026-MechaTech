'use client';

import { useEffect, useRef, type MutableRefObject } from "react";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { adjustPointToCanvas } from "@/app/dashboard/map.utils";

function dist2(a: Coordinate, b: Coordinate): number {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  return dx * dx + dy * dy;
}

function hasPassedWaypoint(car: Coordinate, cur: Coordinate, next: Coordinate): boolean {
  const segX = next.x - cur.x;
  const segY = next.y - cur.y;
  const segLen2 = segX * segX + segY * segY;
  if (segLen2 === 0) return false;
  const carX = car.x - cur.x;
  const carY = car.y - cur.y;
  const dot = carX * segX + carY * segY;
  return dot > segLen2;
}

function norm(v: Coordinate): Coordinate {
  const len = Math.hypot(v.x, v.y);
  if (len === 0) return { x: 0, y: 0 };
  return { x: v.x / len, y: v.y / len };
}

function clamp(n: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, n));
}

function drawCarToTargetConnector(
  ctx: CanvasRenderingContext2D,
  canvasWidth: number,
  canvasHeight: number,
  carWorld: Coordinate | undefined,
  prevCarWorld: Coordinate | undefined,
  targetWorld: Coordinate,
  anchorWorld: Coordinate
) {
  const start = { x: canvasWidth / 2, y: canvasHeight / 2 };
  const end = adjustPointToCanvas(
    { x: targetWorld.x, y: targetWorld.y },
    anchorWorld,
    canvasWidth,
    canvasHeight
  );

  let headingWorld: Coordinate | null = null;
  if (carWorld && prevCarWorld) {
    const dx = carWorld.x - prevCarWorld.x;
    const dy = carWorld.y - prevCarWorld.y;
    if (Math.hypot(dx, dy) > 1e-6) headingWorld = { x: dx, y: dy };
  }
  if (!headingWorld && carWorld) {
    headingWorld = { x: targetWorld.x - carWorld.x, y: targetWorld.y - carWorld.y };
  }
  const headingCanvas = headingWorld ? norm({ x: headingWorld.x, y: -headingWorld.y }) : { x: 1, y: 0 };

  const toEnd = norm({ x: end.x - start.x, y: end.y - start.y });
  const d = Math.hypot(end.x - start.x, end.y - start.y);
  const k = clamp(d * 0.35, 30, 220);

  const c1 = { x: start.x + headingCanvas.x * k, y: start.y + headingCanvas.y * k };
  const c2 = { x: end.x - toEnd.x * k, y: end.y - toEnd.y * k };

  ctx.beginPath();
  ctx.moveTo(start.x, start.y);
  ctx.bezierCurveTo(c1.x, c1.y, c2.x, c2.y, end.x, end.y);
  ctx.stroke();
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

function drawSmoothInterpolatingPath(
  ctx: CanvasRenderingContext2D,
  points: Coordinate[],
  samplesPerSegment: number
) {
  if (points.length < 2) return;

  const pts: Coordinate[] = [
    points[0],
    ...points,
    points[points.length - 1],
  ];

  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);

  for (let i = 0; i < points.length - 1; i++) {
    const p0 = pts[i];
    const p1 = pts[i + 1];
    const p2 = pts[i + 2];
    const p3 = pts[i + 3];

    for (let s = 1; s <= samplesPerSegment; s++) {
      const t = s / samplesPerSegment;
      const p = catmullRomPoint(p0, p1, p2, p3, t);
      ctx.lineTo(p.x, p.y);
    }
  }
}

type Params = {
  canvasRef: MutableRefObject<HTMLCanvasElement | null>;
  coordinates: Coordinate[];
  trackCoordinates: Coordinate[];
  roadObjects: RoadObject[];
  roadObjectImagesRef: MutableRefObject<Map<string, HTMLImageElement>>;
  iconSize?: number;
};

export function useMapCanvasRenderer({
  canvasRef,
  coordinates,
  trackCoordinates,
  roadObjects,
  roadObjectImagesRef,
  iconSize = 32,
}: Params) {
  const displayedCoordinatesRef = useRef<Coordinate[]>([]);
  const latestCoordinatesRef = useRef<Coordinate[]>([]);
  const latestTrackCoordinatesRef = useRef<Coordinate[]>([]);
  const latestRoadObjectsRef = useRef<RoadObject[]>([]);
  const trackIndexRef = useRef<number>(0);
  const trackSignatureRef = useRef<string>("");
  const dirtyRef = useRef<boolean>(true);
  const rafIdRef = useRef<number | null>(null);
  const workerRef = useRef<Worker | null>(null);
  const workerBusyRef = useRef<boolean>(false);

  useEffect(() => {
    latestCoordinatesRef.current = coordinates;
    dirtyRef.current = true;
  }, [coordinates]);

  useEffect(() => {
    latestTrackCoordinatesRef.current = trackCoordinates;
    const first = trackCoordinates[0];
    const last = trackCoordinates[trackCoordinates.length - 1];
    const sig = `${trackCoordinates.length}:${first?.x ?? 0}:${first?.y ?? 0}:${last?.x ?? 0}:${last?.y ?? 0}`;
    if (sig !== trackSignatureRef.current) {
      trackSignatureRef.current = sig;
      trackIndexRef.current = 0;
    }
    dirtyRef.current = true;
  }, [trackCoordinates]);

  useEffect(() => {
    latestRoadObjectsRef.current = roadObjects;
    dirtyRef.current = true;
  }, [roadObjects]);

  useEffect(() => {
    const worker = new Worker(new URL("../app/dashboard/pathSmoothing.worker.ts", import.meta.url), {
      type: "module",
    });
    workerRef.current = worker;
    worker.onmessage = (event: MessageEvent<any>) => {
      const msg = event.data;
      if (!msg || msg.type !== "result") return;
      displayedCoordinatesRef.current = msg.displayedCoordinates ?? [];
      workerBusyRef.current = false;
      dirtyRef.current = true;
    };
    return () => {
      worker.terminate();
      workerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const loop = () => {
      rafIdRef.current = requestAnimationFrame(loop);
      if (!dirtyRef.current) return;

      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      const coords = latestCoordinatesRef.current;
      const trackCoords = latestTrackCoordinatesRef.current;
      const roadObjects = latestRoadObjectsRef.current;

      if (coords.length >= 2 && workerRef.current && !workerBusyRef.current) {
        workerBusyRef.current = true;
        const boundedCoords = coords.slice(Math.max(0, coords.length - 200));
        workerRef.current.postMessage({
          type: "compute",
          width: canvas.width,
          height: canvas.height,
          coordinates: boundedCoords,
          previousDisplayedCoordinates: displayedCoordinatesRef.current,
        });
      }

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      if (trackCoords.length >= 2) {
        const car = coords[coords.length - 1];
        const prevCar = coords.length >= 2 ? coords[coords.length - 2] : undefined;
        const anchor = car ?? { x: 0, y: 0 };

        if (car) {
          let idx = Math.min(trackIndexRef.current, trackCoords.length - 1);
          while (idx < trackCoords.length - 1) {
            const cur = trackCoords[idx];
            const next = trackCoords[idx + 1];
            const reach = Math.max(0.05, Math.min(0.5, Math.sqrt(dist2(cur, next)) * 0.5));
            const reach2 = reach * reach;
            if (dist2(car, cur) <= reach2 || hasPassedWaypoint(car, cur, next)) {
              idx += 1;
              continue;
            }
            break;
          }
          trackIndexRef.current = idx;
        }

        const idx = Math.min(trackIndexRef.current, trackCoords.length - 1);
        const target = trackCoords[idx];
        ctx.strokeStyle = "#00ff00";
        ctx.lineWidth = 4;

        drawCarToTargetConnector(ctx, canvas.width, canvas.height, car, prevCar, target, anchor);

        const remaining = trackCoords.slice(idx);
        const canvasPoints = remaining.map(({ x, y }: Coordinate) =>
          adjustPointToCanvas({ x, y }, anchor, canvas.width, canvas.height)
        );
        drawSmoothInterpolatingPath(ctx, canvasPoints, 10);
        ctx.stroke();
      }

      const trail = displayedCoordinatesRef.current;
      if (trail.length >= 2) {
        ctx.strokeStyle = "red";
        ctx.lineWidth = 8;
        ctx.beginPath();
        trail.forEach(({ x, y }: Coordinate, idx: number) => {
          if (idx === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();
      }

      const last = coords[coords.length - 1] ?? { x: 0, y: 0 };
      for (const roadObject of roadObjects) {
        const img = roadObjectImagesRef.current.get(roadObject.name);
        if (!img || !img.complete) continue;

        const { x, y } = adjustPointToCanvas(
          { x: roadObject.x, y: roadObject.y },
          last,
          canvas.width,
          canvas.height
        );

        const headingDeg = Number.isFinite(roadObject.heading) ? roadObject.heading : 0;
        const headingRad = (headingDeg * Math.PI) / 180;

        ctx.save();
        ctx.translate(x, y);
        if (headingRad !== 0) {
          ctx.rotate(headingRad);
        }
        ctx.drawImage(img, -iconSize / 2, -iconSize / 2, iconSize, iconSize);
        ctx.restore();
      }

      dirtyRef.current = workerBusyRef.current;
    };

    rafIdRef.current = requestAnimationFrame(loop);
    return () => {
      if (rafIdRef.current !== null) cancelAnimationFrame(rafIdRef.current);
      rafIdRef.current = null;
    };
  }, [canvasRef, roadObjectImagesRef, iconSize]);
}
