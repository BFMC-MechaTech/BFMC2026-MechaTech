export interface RoadObject {
  id: number;
  name: string;
  x: number;
  y: number;
  heading: number;
  trafficLightState?: "red" | "yellow" | "green" | null;
}
