'use client';

import { useEffect, useRef, type MutableRefObject } from "react";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { adjustPointToCanvas } from "@/app/dashboard/map.utils";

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

  // Duplicate endpoints for boundary conditions
  const pts: Coordinate[] = [
    points[0],
    ...points,
    points[points.length - 1],
  ];

  ctx.beginPath();
  ctx.moveTo(points[0].x, points[0].y);

  // Segment i goes from points[i] -> points[i+1]
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = pts[i];
    const p1 = pts[i + 1];
    const p2 = pts[i + 2];
    const p3 = pts[i + 3];

    // t=0 is exactly p1 (already drawn); t=1 is exactly p2 (next original point)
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
        const anchor = coords[coords.length - 1] ?? { x: 0, y: 0 };
        ctx.strokeStyle = "#00ff00";
        ctx.lineWidth = 4;
        // Transform world -> canvas once, then draw a smooth interpolating curve through all points
        const canvasPoints = trackCoords.map(({ x, y }: Coordinate) =>
          adjustPointToCanvas({ x, y }, anchor, canvas.width, canvas.height)
        );
        drawSmoothInterpolatingPath(ctx, canvasPoints, 12);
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
