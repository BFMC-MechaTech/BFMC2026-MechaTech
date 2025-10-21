export interface SensorConfiguration {
    NAME: string;
    URL: string;
    UNIT: string;
};

export const SENSORS: Record<string, SensorConfiguration> = {
    BATTERY_LEVEL: {
      NAME: "battery level",
      URL: "\\battery-level.png",
      UNIT: "%"
    },
    APPLIED_STEERING: {
      NAME: "applied steering",
      URL: "\\applied-steering.png",
      UNIT: "°"
    }
};
