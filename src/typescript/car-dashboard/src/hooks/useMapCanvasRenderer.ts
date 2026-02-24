'use client';

import { useEffect, useRef, type MutableRefObject } from "react";
import { Coordinate } from "@/model/Coordinate";
import { RoadObject } from "@/model/RoadObject";
import { ROAD_OBJECT_ICON_SPECS } from "@/constant/RoadObjectIconConstants";
import { TRACK_WAYPOINT_REACHED_RADIUS } from "@/constant/MapConstants";
import {
  adjustPointToCanvas,
  getBezierCurvePointsDeCasteljau,
  getDistanceBetweenPoints,
} from "@/utils/map/mapMath.utils";

function getLatestReachedWaypoint(
  carCoordinate: Coordinate,
  trackCoordinates: Coordinate[],
  currentIndex: number
): number {
  if (trackCoordinates.length === 0) return 0;

  let closestIndex = currentIndex;
  let minDistance = Infinity;

  for (let index = currentIndex; index < trackCoordinates.length; index++) {
    const distance = getDistanceBetweenPoints(
      carCoordinate.x,
      carCoordinate.y,
      trackCoordinates[index].x,
      trackCoordinates[index].y
    );

    if (distance < minDistance) {
      minDistance = distance;
      closestIndex = index;
    }

    if (distance > minDistance + TRACK_WAYPOINT_REACHED_RADIUS) {
      break;
    }
  }

  return Math.min(closestIndex, trackCoordinates.length - 1);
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
        const anchor = carCoordinate ?? { x: 0, y: 0 };

        ctx.strokeStyle = "#00ff00";
        ctx.lineWidth = 4;

        const remaining = trackCoords.slice(idx);
        const canvasPoints = remaining.map(({ x, y }: Coordinate) =>
          adjustPointToCanvas({ x, y }, anchor, canvas.width, canvas.height)
        );
        ctx.beginPath();
        canvasPoints.forEach(({ x, y }: Coordinate, i: number) => {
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

      const toTrafficLightIconKey = (obj: RoadObject): string => {
        if (obj.trafficLightState) return `light_${String(obj.trafficLightState)}`;
        return obj.name;
      };

      const last = coords[coords.length - 1] ?? { x: 0, y: 0 };
      for (const roadObject of roadObjects) {
        const img = roadObjectImagesRef.current.get(toTrafficLightIconKey(roadObject));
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
