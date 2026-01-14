import { Coordinate } from "@/model/Coordinate";
import { adjustPointToCanvas } from "./map.utils";

type ComputeRequest = {
  type: "compute";
  width: number;
  height: number;
  coordinates: Coordinate[];
  previousDisplayedCoordinates: Coordinate[];
};

type ComputeResponse = {
  type: "result";
  displayedCoordinates: Coordinate[];
};

function adjustPathCoordinates(
  coordinates: Coordinate[],
  width: number,
  height: number
): Coordinate[] {
  const last = coordinates[coordinates.length - 1] ?? { x: 0, y: 0 };
  return coordinates.map(({ x, y }) =>
    adjustPointToCanvas({ x, y }, last, width, height)
  );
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

function computeDisplayedCoordinates(
  coordinates: Coordinate[],
  width: number,
  height: number,
  previousDisplayedCoordinates: Coordinate[]
): Coordinate[] {
  const adjustedCoordinates = adjustPathCoordinates(coordinates, width, height);
  if (adjustedCoordinates.length < 2) return previousDisplayedCoordinates;

  const control = adjustedCoordinates.slice(Math.max(0, adjustedCoordinates.length - 100));
  const steps = Math.min(100, 6 * Math.min(control.length, 80));
  const newDisplayCoordinates: Coordinate[] = [];

  for (let i = 0; i < steps; i++) {
    const t = i / steps;
    const coordinate = deCasteljauIterative(control, t);
    newDisplayCoordinates.push(coordinate);
  }

  const temp = previousDisplayedCoordinates.map(({ x, y }) => ({
    x: x - (control[control.length - 1].x - newDisplayCoordinates[newDisplayCoordinates.length - 1].x),
    y: y - (control[control.length - 1].y - newDisplayCoordinates[newDisplayCoordinates.length - 1].y),
  }));

  return [...temp.slice(0, -steps), ...newDisplayCoordinates];
}

const ctx = self as unknown as Worker;

ctx.onmessage = (event: MessageEvent<ComputeRequest>) => {
  const msg = event.data;
  if (!msg || msg.type !== "compute") return;

  const displayed = computeDisplayedCoordinates(
    msg.coordinates,
    msg.width,
    msg.height,
    msg.previousDisplayedCoordinates
  );

  const response: ComputeResponse = { type: "result", displayedCoordinates: displayed };
  (self as any).postMessage(response);
};
