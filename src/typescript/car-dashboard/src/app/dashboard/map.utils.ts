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
