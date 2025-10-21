import PartronicSensorAnimation from "@/components/PartronicSensorAnimation";
import React from "react";

type CarDisplayProps = {
  sensorsData: Map<string, string>;
};

const CarDisplay: React.FC<CarDisplayProps> = ({ sensorsData }) => {
  const sensorPositions = [
    { top: "60px", left: "-5px", rotate: "69deg", key: "front left distance" },
    { top: "60px", right: "-5px", rotate: "111deg", key: "front right distance" },
    { bottom: "60px", left: "9px", rotate: "270deg", key: "rear distance" },
    { bottom: "65px", left: "10px", rotate: "360deg", key: "left distance" },
    { bottom: "65px", right: "10px", rotate: "180deg", key: "right distance" },
  ];

  return (
    <div className="relative flex items-center justify-center w-full aspect-[1/2] rotate-[270deg]">
      <div className="absolute w-[160px] h-[320px] top-[40px]">
        <svg className="absolute w-0 h-0">
          <defs>
            <linearGradient id="grad1" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="30%" stopColor="white" stopOpacity="0.5" />
              <stop offset="60%" stopColor="transparent" stopOpacity="1" />
            </linearGradient>
          </defs>
        </svg>

        {sensorPositions.map(({ top, bottom, left, right, rotate, key }, index) => {
          const sensorValue = parseInt(sensorsData.get(key) || "75");

          return <PartronicSensorAnimation key={index} sensorValue={sensorValue} position={{ top, bottom, left, right, rotate }} />;
        })}

        <div className="absolute top-1/2 left-1/2 h-[120px] transform -translate-x-1/2 -translate-y-1/2">
          <img src="/car_sensors1.png" alt="car" className="w-full h-full object-contain" />
        </div>
      </div>
    </div>
  );
};

export default CarDisplay;
