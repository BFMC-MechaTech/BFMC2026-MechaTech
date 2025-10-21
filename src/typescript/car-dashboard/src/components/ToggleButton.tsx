import React from "react";

const ToggleButton = ({ label, value, onToggle }: { label: string, value: boolean, onToggle: () => void }) => {
  return (
    <div className="flex items-center space-x-2 p-2 min-h-[20px]">
      <svg width="80" height="30">
        <text
          x="50%"
          y="50%"
          textAnchor="middle"
          alignmentBaseline="middle"
          fontSize="16px"
          fontWeight="bold"
          fill="white"
          stroke="black"
          strokeWidth="4px"
          paintOrder="stroke"
        >
          {label}
        </text>
      </svg>
      <button
        onClick={onToggle}
        className={`w-16 h-8 flex items-center rounded-full border-2 border-black p-1 transition-all duration-300
          ${value ? "bg-[#E04F2F]" : "bg-[#0C2C54]"}`}
      >
        <div
          className={`w-6 h-6 rounded-full border-2 border-black transition-all duration-300
            ${value ? "bg-[#0C2C54] translate-x-0" : "bg-[#E04F2F] translate-x-7"}`}
        />
      </button>
    </div>
  );
};

export default ToggleButton;