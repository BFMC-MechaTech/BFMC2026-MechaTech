export interface SensorConfiguration {
    NAME: string;
    URL: string | null;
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
    },
    SPEED: {
      NAME: "measured speed",
      URL: null,
      UNIT: "CM/S"
    }
};

export const FILTER_COEF = 0.5;
