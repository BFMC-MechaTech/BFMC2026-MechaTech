"use client";

import React from "react";

type PillActionButtonProps = {
  title: string;
  onClick: () => void;
  className?: string;
  fillClassName?: string;
  disabled?: boolean;
};

const PillActionButton: React.FC<PillActionButtonProps> = ({
  title,
  onClick,
  className,
  fillClassName,
  disabled = false,
}) => {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`w-full h-full rounded-full p-[3%] pb-[5%] bg-[#d9dde5] ${className ?? ""}`}
    >
      <div
        className={`w-full h-full rounded-full flex items-center justify-center ${fillClassName}`}
      >
        <span className="text-white font-semibold text-xl select-none">
          {title}
        </span>
      </div>
    </button>
  );
};

export default PillActionButton;
