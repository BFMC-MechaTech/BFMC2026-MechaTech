"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type FC,
  type MutableRefObject,
  type ReactNode,
} from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Coordinate } from "@/model/Coordinate";
import { Coordinates as CoordinatesPayload } from "@/model/Coordinates";
import { RoadObject } from "@/model/RoadObject";
import { RoadObjects } from "@/model/RoadObjects";
import {
  COORDINATE_APPEND_DISTANCE_THRESHOLD,
  MAP_SCALE,
  METER_TO_PIXELS,
  TRACK_POINTS_BETWEEN_WAYPOINTS,
} from "@/constant/MapConstants";
import { getDistanceBetweenPoints } from "@/utils/map/mapMath.utils";

interface MapContextType {
  triggerUpdate: boolean;
  updateCanvas: (value: boolean) => void;
  coordinates: Coordinate[];
  trackCoordinates: Coordinate[];
  roadObjects: RoadObject[];
  roadObjectImagesRef: MutableRefObject<Map<string, HTMLImageElement>>;
};

const mapContext = createContext<MapContextType | undefined>(undefined);

export const useMapContext = () => {
  const context = useContext(mapContext);
  if (!context) throw new Error("useMapContext must be used within a MapProvider");
  return context;
};

export const MapProvider: FC<{ children: ReactNode }> = ({ children }) => {
  const [triggerUpdate, setTriggerUpdate] = useState<boolean>(false);
  const [coordinates, setCoordinates] = useState<Coordinate[]>([]);
  const [trackCoordinates, setTrackCoordinates] = useState<Coordinate[]>([]);
  const [roadObjects, setRoadObjects] = useState<RoadObject[]>([]);
  const roadObjectImagesRef = useRef<Map<string, HTMLImageElement>>(new Map());

  const updateCanvas = (value: boolean) => {
    setTriggerUpdate(value);
  };

  const reset = useCallback(() => {
    setCoordinates([]);
    setTrackCoordinates([]);
    setRoadObjects([]);
  }, []);

  useEffect(() => {
    if (!triggerUpdate) return;
    reset();
    setTriggerUpdate(false);
  }, [triggerUpdate, reset]);

  useSubscribeToTopic("/topic/coordinates", (message) => {
    const { x, y } = JSON.parse(message.body);
    const newCoordinate: Coordinate = {
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
    };
    setCoordinates((previousCoordinates: Coordinate[]) => {
      if (previousCoordinates.length <= 2) return [...previousCoordinates, newCoordinate];

      const previousCoordinate = previousCoordinates[previousCoordinates.length - 2];
      const currentCoordinate = previousCoordinates[previousCoordinates.length - 1];
      const distanceBetweenPreviousAndNew = getDistanceBetweenPoints(
        previousCoordinate.x,
        previousCoordinate.y,
        newCoordinate.x,
        newCoordinate.y
      );
      const distanceBetweenCurrentAndNew = getDistanceBetweenPoints(
        currentCoordinate.x,
        currentCoordinate.y,
        newCoordinate.x,
        newCoordinate.y
      );

      if (distanceBetweenCurrentAndNew < COORDINATE_APPEND_DISTANCE_THRESHOLD
        && distanceBetweenPreviousAndNew < distanceBetweenCurrentAndNew) {
        return previousCoordinates;
      }

      return [...previousCoordinates, newCoordinate];
    });
  });

  useSubscribeToTopic("/topic/track/coordinates", (message) => {
    const payload = JSON.parse(message.body) as CoordinatesPayload;
    const normalized = (payload.coordinates ?? []).map(({ x, y }) => ({
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
    }));

    // interpolation of track coordinates to ensure smooth tracking
    const densify = (points: Coordinate[], pointsBetween: number): Coordinate[] => {
      const out: Coordinate[] = [];
      for (let i = 0; i < points.length - 1; i++) {
        const a = points[i];
        const b = points[i + 1];
        out.push(a);
        for (let j = 1; j <= pointsBetween; j++) {
          const t = j / (pointsBetween + 1);
          out.push({
            x: a.x + (b.x - a.x) * t,
            y: a.y + (b.y - a.y) * t,
          });
        }
      }
      out.push(points[points.length - 1]);
      return out;
    };

    setTrackCoordinates(densify(normalized, TRACK_POINTS_BETWEEN_WAYPOINTS));
  });

  useSubscribeToTopic("/topic/road-objects", (message) => {
    const payload = JSON.parse(message.body) as RoadObjects;
    const normalized: RoadObject[] = payload.roadObjects.map(
      ({ id, name, x, y, heading, trafficLightState }) => ({
      id: Number(id),
      name,
      x: (x / METER_TO_PIXELS) * MAP_SCALE,
      y: (y / METER_TO_PIXELS) * MAP_SCALE,
      heading: Number(heading ?? 0),
      trafficLightState: trafficLightState,
    }));

    setRoadObjects(() => {
      return normalized;
    });

    const toTrafficLightIconKey = (obj: RoadObject): string => {
      if (obj.name !== "traffic_light") return obj.name;
      return `traffic_light_${String(obj.trafficLightState).toLowerCase()}`;
    };

    for (const obj of normalized) {
      const iconKey = toTrafficLightIconKey(obj);
      if (!roadObjectImagesRef.current.has(iconKey)) {
        const img = new Image();
        img.onload = () => {
          setRoadObjects((prev: RoadObject[]) => [...prev]);
        };
        img.onerror = () => console.error("Missing road object icon:", iconKey);
        img.src = `/road-objects/${iconKey}.png`;
        roadObjectImagesRef.current.set(iconKey, img);
      }
    }
  });
  return (
    <mapContext.Provider
      value={{
        triggerUpdate,
        updateCanvas,
        coordinates,
        trackCoordinates,
        roadObjects,
        roadObjectImagesRef,
      }}
    >
      {children}
    </mapContext.Provider>
  );
};
