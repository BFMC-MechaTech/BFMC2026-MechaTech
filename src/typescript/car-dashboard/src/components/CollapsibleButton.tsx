"use client";

import { useState, ReactNode } from "react";
import { motion } from "framer-motion";

type CollapsibleButtonProps = {
    mainButtonTitle: string;
    menuContent: ReactNode;
};

const CollapsibleButton: React.FC<CollapsibleButtonProps> = ({ mainButtonTitle, menuContent }) => {
    const [isOpen, setIsOpen] = useState(false);

    const handleMouseEnter = () => {
        setIsOpen(true);
    };

    const handleMouseLeave = () => {
        setIsOpen(false);
    };

    return (
        <div className="relative flex items-center justify-end w-1/4 z-50 pr-[15px]">
            <button
                onMouseEnter={handleMouseEnter}  // Trigger on hover
                onMouseLeave={handleMouseLeave}  // Close on mouse leave
                className="w-40 h-10 bg-[#F5DEB3] border-2 border-black rounded-2xl text-black font-bold hover:text-blue-500 text-lg"
            >
                {mainButtonTitle}
            </button>

            <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: isOpen ? "auto" : 0, opacity: isOpen ? 1 : 0 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="absolute right-[-65px] top-[-10px] -translate-x-1/2 mt-2 w-40 bg-[#F5DEB3] border-2 border-black rounded-2xl overflow-hidden shadow-lg"
            >
                <div className="flex flex-col items-center text-black font-bold text-lg"
                    onMouseEnter={handleMouseEnter}
                    onMouseLeave={handleMouseLeave}
                >
                    <button
                        className="w-20 h-10 bg-[#F5DEB3] rounded-2xl hover:text-blue-500 text-lg"
                    >
                        {mainButtonTitle}
                    </button>
                    {menuContent}
                </div>
            </motion.div>
        </div>
    );
};

export default CollapsibleButton;
