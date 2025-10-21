import React from "react";

type CardSensorContainerStyle = {
  children: React.ReactNode;
  className?: string;
};

const CardSensorContainer: React.FC<CardSensorContainerStyle> = ({ children, className }) => {
  return (
    <div className={`bg-[#323232] relative flex-col border-4 border-white h-[9rem] flex items-center justify-center rounded-2xl h-full p-[5px]`}>
        <div className={`w-full h-full flex flex-col items-center justify-center ${className} rounded-[8px]`}>
          {children}
        </div>
    </div>
  );
};

export default CardSensorContainer;
