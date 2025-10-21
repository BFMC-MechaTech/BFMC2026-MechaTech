import React from "react";

interface SpidometerStyle {
  sensorValue: number;
  className?: string;
}

const Spidometer: React.FC<SpidometerStyle> = ({ sensorValue, className }) => {
  return (
    <div
      className={`relative w-[250px] h-full bg-[#004F6E] rounded-2xl border-[6px] border-[#A7BAC7] flex items-center justify-center overflow-hidden ${className}`}
    >
      <div className="absolute inset-0 w-[70%]">
        <div className="absolute top-[30%] left-[10%] w-3 h-3 bg-[#6CA89C]" />
        <div className="absolute top-[20%] left-1/2 w-3 h-3 bg-[#D8B13A] transform -translate-x-1/2 -translate-y-1/2" />
        <div className="absolute top-[30%] right-[10%] w-3 h-3 bg-[#D43D2D]" />

        <img 
          src="/arrow.png"
          alt="Placeholder image"
          className="absolute top-[90%] left-1/2 w-[80px] object-cover"
          style={{
            transform: `translate(-50%, -50%) rotate(${sensorValue * 2}deg)`,
          }}
        />
      </div>

      <div className="absolute top-0 left-[70%] h-full border-l-4 border-dashed border-[#A7BAC7]" />

      <div className="absolute right-4 top-1/2 transform -translate-y-1/2 text-white text-xl font-bold text-right leading-tight">
        <div>{sensorValue}</div>
        <div className="text-sm">CM/S</div>
      </div>
    </div>
  );
};

export default Spidometer;
