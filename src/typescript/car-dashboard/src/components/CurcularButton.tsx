'use client';

import { AnimatePresence, motion } from "framer-motion";
import React from "react";

type CurcularButtonProps = {
  animationClassName?: string;
  buttonClassName?: string;
  onClick: () => void;
  title: string;
};

const CurcularButton: React.FC<CurcularButtonProps> = ({ animationClassName, buttonClassName, onClick, title }) => {
  return (
    <AnimatePresence mode="wait" initial={true}>
      <motion.div
        key={title}
        initial={{ opacity: 0.7, scale: 1 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0.7, scale: 0.7 }}
        transition={{ duration: 0.3, ease: "easeInOut" }}
        className={animationClassName}
      >
      <button
        onClick={onClick}
      >
        <div className={`absolute inset-0 flex items-center justify-center w-full h-full border-[4px] border-[#E8E2D0] rounded-full ${buttonClassName}`}>
          <div className="absolute inset-0 flex items-center justify-center w-full h-full border-[5px] border-black rounded-full overflow-hidden">
            <span className="relative text-black font-bold text-md">{title}</span>
          </div>
        </div>
      </button>
    </motion.div>
  </AnimatePresence>
  );
};

export default CurcularButton;
