'use client';

import { useEffect, useRef, type MutableRefObject } from "react";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { ROAD_OBJECT_ICON_SPECS } from "@/constant/RoadObjectIconConstants";
import {
  adjustPointToCanvas,
  getBezierCurvePointsDeCasteljau,
  getCatmullRomCurvePoints,
  getDistanceBetweenPoints,
  isWithinRadius,
  getLimitedValue,
  norm,
} from "@/utils/map/mapMath.utils";

function getLatestReachedWaypoint(
  carCoordinate: Coordinate,
  trackCoordinates: Coordinate[],
  currentIndex: number
): number {
  let idx = Math.min(currentIndex, trackCoordinates.length - 1);
  while (idx < trackCoordinates.length - 1) {
    const cur = trackCoordinates[idx];
    const next = trackCoordinates[idx + 1];
    const distance = getLimitedValue(
      getDistanceBetweenPoints(cur.x, cur.y, next.x, next.y) * 0.5,
      0.05,
      0.5
    );
    if (isWithinRadius(carCoordinate, cur, distance)) {
      idx += 1;
      continue;
    }
    break;
  }
  return idx;
}

function getCarToTargetConnectorCurvePoints(
  canvasWidth: number,
  canvasHeight: number,
  carWorld: Coordinate | undefined,
  prevCarWorld: Coordinate | undefined,
  targetWorld: Coordinate,
  anchorWorld: Coordinate
): Coordinate[] {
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
  const distanceBetweenStartEnd = getDistanceBetweenPoints(start.x, start.y, end.x, end.y);
  const k = getLimitedValue(distanceBetweenStartEnd * 0.35, 30, 220);

  const c1 = { x: start.x + headingCanvas.x * k, y: start.y + headingCanvas.y * k };
  const c2 = { x: end.x - toEnd.x * k, y: end.y - toEnd.y * k };

  const steps = Math.round(getLimitedValue(distanceBetweenStartEnd * 0.6, 40, 180));
  return getBezierCurvePointsDeCasteljau([start, c1, c2, end], steps);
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
  const latestCoordinatesRef = useRef<Coordinate[]>([]);
  const latestTrackCoordinatesRef = useRef<Coordinate[]>([]);
  const latestRoadObjectsRef = useRef<RoadObject[]>([]);
  const trackIndexRef = useRef<number>(0);
  const trackSignatureRef = useRef<string>("");
  const rafIdRef = useRef<number | null>(null);

  useEffect(() => {
    latestCoordinatesRef.current = coordinates;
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
  }, [trackCoordinates]);

  useEffect(() => {
    latestRoadObjectsRef.current = roadObjects;
  }, [roadObjects]);

  useEffect(() => {
    const loop = () => {
      rafIdRef.current = requestAnimationFrame(loop);

      const canvas = canvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      const coords = latestCoordinatesRef.current;
      const trackCoords = latestTrackCoordinatesRef.current;
      const roadObjects = latestRoadObjectsRef.current;

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      if (trackCoords.length >= 2) {
        const carCoordinate = coords[coords.length - 1];

        if (carCoordinate) trackIndexRef.current = getLatestReachedWaypoint(carCoordinate, trackCoords, trackIndexRef.current);

        const idx = Math.min(trackIndexRef.current, trackCoords.length - 1);
        const target = trackCoords[idx];
        const prevCar = coords.length >= 2 ? coords[coords.length - 2] : undefined;
        const anchor = carCoordinate ?? { x: 0, y: 0 };

        const connectorPoints = getCarToTargetConnectorCurvePoints(
          canvas.width,
          canvas.height,
          carCoordinate,
          prevCar,
          target,
          anchor
        );

        ctx.strokeStyle = "#00ff00";
        ctx.lineWidth = 4;

        if (connectorPoints.length >= 2) {
          ctx.beginPath();
          connectorPoints.forEach(({ x, y }, i) => {
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          });
          ctx.stroke();
        }

        const remaining = trackCoords.slice(idx);
        const canvasPoints = remaining.map(({ x, y }: Coordinate) =>
          adjustPointToCanvas({ x, y }, anchor, canvas.width, canvas.height)
        );
        const smoothTrack = getCatmullRomCurvePoints(canvasPoints, 10);
        ctx.beginPath();
        smoothTrack.forEach(({ x, y }, i) => {
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();
      }

      if (coords.length >= 2) {
        const anchor = coords[coords.length - 1] ?? { x: 0, y: 0 };
        const bounded = coords.slice(Math.max(0, coords.length - 100));
        const canvasTrail = bounded.map(({ x, y }: Coordinate) =>
          adjustPointToCanvas({ x, y }, anchor, canvas.width, canvas.height)
        );
        const curvePoints = getBezierCurvePointsDeCasteljau(canvasTrail, 100);

        ctx.strokeStyle = "red";
        ctx.lineWidth = 8;
        ctx.beginPath();
        curvePoints.forEach(({ x, y }, i) => {
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        });
        ctx.stroke();
      }

      const last = coords[coords.length - 1] ?? { x: 0, y: 0 };
      for (const roadObject of roadObjects) {
        console.log(roadObjects);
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
        const imageData = ROAD_OBJECT_ICON_SPECS.find(spec => spec.name === roadObject.name)!;
        ctx.drawImage(img, -imageData.width / 2, -imageData.height / 2, imageData.width, imageData.height);
        ctx.restore();
      }
    };

    rafIdRef.current = requestAnimationFrame(loop);
    return () => {
      if (rafIdRef.current !== null) cancelAnimationFrame(rafIdRef.current);
      rafIdRef.current = null;
    };
  }, [canvasRef, roadObjectImagesRef, iconSize]);
}
