"use client";

import React from "react";

type CardImageContainerProps = {
  children: React.ReactNode;
  containerClassName?: string;
  secondContainerClassName?: string;
};

const CardImageContainer: React.FC<CardImageContainerProps> = ({
  children,
  containerClassName = "",
  secondContainerClassName = "",
}) => {
  return (
    <div className="border-[6px] border-white rounded-[20px] h-full">
      <div
        className={`h-full flex items-center justify-center rounded-[20px] p-[13px] ${containerClassName}`}
      >
        <div
          className={`h-full flex items-center justify-center rounded-[13px] overflow-hidden w-full ${secondContainerClassName}`}
        >
          {children}
        </div>
      </div>
    </div>
  );
};

export default CardImageContainer;
