export type RoadObjectIconSpec = {
  name: string;
  width: number;
  height: number;
};

export const ROAD_OBJECT_ICON_SPECS: RoadObjectIconSpec[] = [
  { name: "car", width: 32.0, height: 60.0 },
  { name: "crosswalk", width: 32.0, height: 32.0 },
  { name: "highway_entrance", width: 27.0, height: 38.0 },
  { name: "highway_exit", width: 27.0, height: 38.0 },
  { name: "traffic_light_red", width: 11.5, height: 32.0 },
  { name: "traffic_light_yellow", width: 11.5, height: 32.0 },
  { name: "traffic_light_green", width: 11.5, height: 32.0 },
  { name: "lucy", width: 50.0, height: 55.0 },
  { name: "no-entry", width: 32.0, height: 32.0 },
  { name: "one-way", width: 32.0, height: 32.0 },
  { name: "parking", width: 32.0, height: 32.0 },
  { name: "priority", width: 32.0, height: 32.0 },
  { name: "round-about", width: 32.0, height: 32.0 },
  { name: "stop", width: 32.0, height: 32.0 },
];
