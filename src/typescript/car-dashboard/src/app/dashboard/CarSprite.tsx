'use client';

import React, { useEffect, useRef, useState } from "react";

type CarSpriteProps = {
  sensorsData?: Map<string, string>;
};

const CarSprite: React.FC<CarSpriteProps> = ({ sensorsData }) => {
  const [displayRotation, setDisplayRotation] = useState(0);
  const rawSensorRotation = Number(sensorsData?.get("rotation") ?? 0);

  useEffect(() => {
    let delta = ((rawSensorRotation - (displayRotation % 360) + 540) % 360) - 180;
    const finalRotation = displayRotation + delta;
    setDisplayRotation(finalRotation);
  }, [rawSensorRotation]);

  return (
    <img
      src="/car_sensors1.png"
      alt="car"
      className="absolute top-1/2 left-1/2 w-[60px] h-[60px] object-contain transition-transform duration-400 ease-linear will-change-transform"
      style={{
        transform: `translate(-50%, -50%) rotate(${displayRotation}deg)`,
      }}
    />
  );
};

export default CarSprite;
