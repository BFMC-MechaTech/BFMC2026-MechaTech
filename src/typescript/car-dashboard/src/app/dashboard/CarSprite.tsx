'use client';

import React from "react";

type CarSpriteProps = {
  sensorsData?: Map<string, string>;
};

const CarSprite: React.FC<CarSpriteProps> = ({ sensorsData }) => {
  const alignCarOrientationAngle = () => {
    return Number(sensorsData?.get("rotation") ?? 0);
  }

  return (
    <img
      src="/car_sensors1.png"
      alt="car"
      className="absolute top-1/2 left-1/2 w-[60px] h-[60px] object-contain transition-transform duration-400 ease-linear will-change-transform"
      style={{
        transform: `translate(-50%, -50%) rotate(${alignCarOrientationAngle()}deg)`,
      }}
    />
  );
};

export default CarSprite;
