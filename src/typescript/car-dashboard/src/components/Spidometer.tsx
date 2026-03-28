import { SENSORS } from "@/constant/SensorsConstants";
import React from "react";

interface SpidometerStyle {
  sensorValue: number;
  className?: string;
}

const Spidometer: React.FC<SpidometerStyle> = ({ sensorValue, className }) => {
  return (
    <div
      className={`relative w-full aspect-[8/4] bg-[#004F6E] rounded-2xl border-[6px] border-[#A7BAC7] flex items-center justify-center overflow-hidden ${className}`}
    >
      <div className="absolute inset-0 w-[70%]">

        <div className="absolute top-[30%] left-[10%] w-[8%] bg-[#6CA89C] aspect-square" />
        <div className="absolute top-[20%] left-1/2 w-[8%] bg-[#D8B13A] aspect-square -translate-x-1/2 -translate-y-1/2" />
        <div className="absolute top-[30%] right-[10%] w-[8%] bg-[#D43D2D] aspect-square" />

        <img 
          src="/arrow.png"
          alt="Arrow"
          className="absolute top-[90%] left-1/2 w-[50%] object-contain transition-transform duration-200 ease-linear will-change-transform"
          style={{
            transform: `translate(-50%, -50%) rotate(${sensorValue * 2}deg)`,
          }}
        />
      </div>

      <div className="absolute top-0 left-[70%] h-full border-l-4 border-dashed border-[#A7BAC7]" />

      <div className="absolute right-[6%] top-1/2 -translate-y-1/2 text-white font-bold leading-tight text-[120%]">
        <div className="text-center">{sensorValue}</div>
        <div className="text-right">{SENSORS.SPEED.UNIT}</div>
      </div>
    </div>
  );
};

export default Spidometer;
