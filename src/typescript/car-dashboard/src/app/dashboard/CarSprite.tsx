'use client';

import React from "react";

type CarSpriteProps = {
  sensorsData?: Map<string, string>;
};

const CarSprite: React.FC<CarSpriteProps> = ({ sensorsData }) => {
  const alignCarOrientationAngle = () => {
    const relativeAngle = Number(sensorsData?.get("relative angle") ?? 0);
    const direction = Number(sensorsData?.get("direction") ?? 0);
    const orientationAngle = relativeAngle + 90 * direction
    return (orientationAngle + 180) % 360 - 180;
  }

  return (
    <img
      src="/car_sensors1.png"
      alt="car"
      className="absolute top-1/2 left-1/2 w-[60px] h-[60px] object-contain"
      style={{
        transform: `translate(-50%, -50%) rotate(${alignCarOrientationAngle()}deg)`,
      }}
    />
  );
};

export default CarSprite;
