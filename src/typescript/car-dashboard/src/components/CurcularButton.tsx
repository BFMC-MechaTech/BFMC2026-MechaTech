'use client';

import React from "react";

type CurcularButtonProps = {
  className?: string;
  onClick: () => void;
  title: string;
};

const CurcularButton: React.FC<CurcularButtonProps> = ({ className, onClick, title }) => {
  return (
  <button
    onClick={onClick}
  >
    <div className={`absolute inset-0 flex items-center justify-center w-full h-full border-[4px] border-[#E8E2D0] rounded-full ${className}`}>
      <div className="absolute inset-0 flex items-center justify-center w-full h-full border-[5px] border-black rounded-full overflow-hidden">
        <span className="relative text-black font-bold text-md">{title}</span>
      </div>
    </div>
  </button>
  );
};

export default CurcularButton;
