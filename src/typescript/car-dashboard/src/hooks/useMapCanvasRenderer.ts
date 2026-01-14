'use client';

import { useEffect, useRef } from "react";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { prepareRoadObjectsToDraw } from "@/app/dashboard/signDrawing.utils";

type Params = {
  canvasRef: React.MutableRefObject<HTMLCanvasElement | null>;
  coordinates: Coordinate[];
  roadObjects: RoadObject[];
  roadObjectImagesRef: React.MutableRefObject<Map<string, HTMLImageElement>>;
  iconSize?: number;
};

export function useMapCanvasRenderer({
  canvasRef,
  coordinates,
  roadObjects,
  roadObjectImagesRef,
  iconSize = 32,
}: Params) {
  const displayedCoordinatesRef = useRef<Coordinate[]>([]);
  const latestCoordinatesRef = useRef<Coordinate[]>([]);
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
      const signs = latestRoadObjectsRef.current;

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
      const placements = prepareRoadObjectsToDraw(
        signs,
        canvas.width,
        canvas.height,
        last,
        roadObjectImagesRef.current,
        iconSize
      );
      for (const { img, x, y, size } of placements) {
        ctx.drawImage(img, x - size / 2, y - size / 2, size, size);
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
