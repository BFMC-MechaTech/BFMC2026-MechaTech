import React from "react";

type SensorPathProps = {
  sensorValue: number;
  position: { top?: string; bottom?: string; left?: string; right?: string; rotate: string };
};

const PartronicSensorAnimation: React.FC<SensorPathProps> = ({ sensorValue, position }) => {
  const lineAdjustment = (sensorValue: number) => {
    const number = 0.26 * sensorValue + 15.5;
    const offsetY = number;
    const offsetX = -2.56 * offsetY - 0.256;
    const curveAngle = -1.1 * offsetX;
    return { offsetY, offsetX, curveAngle };
  };

  const { offsetY, offsetX, curveAngle } = lineAdjustment(sensorValue);

  return (
    <svg
      width="140"
      height="140"
      viewBox="0 0 200 200"
      className="absolute"
      style={{
        top: position.top,
        bottom: position.bottom,
        left: position.left,
        right: position.right,
        transform: `rotate(${position.rotate})`,
      }}
    >
      <g transform="translate(100,100)">
        <path d="M0 0 L-90 35 A99 99 0 0 1 -90 -35 Z" fill="url(#grad1)" />
        <path
          d={`M${offsetX} ${offsetY} A${curveAngle} ${curveAngle} 0 0 1 ${offsetX} ${-offsetY}`}
          stroke="red"
          strokeWidth="5"
          fill="transparent"
        />
      </g>
    </svg>
  );
};

export default PartronicSensorAnimation;
