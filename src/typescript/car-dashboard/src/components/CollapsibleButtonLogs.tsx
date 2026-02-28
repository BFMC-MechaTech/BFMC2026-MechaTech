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
        <div className="relative flex items-center justify-center w-[130px] z-50">
            <button
                onMouseEnter={handleMouseEnter}  // Trigger on hover
                onMouseLeave={handleMouseLeave}  // Close on mouse leave
                className="w-[130px] h-[50px] bg-[#F5DEB3] border-2 border-black rounded-3xl text-black font-bold hover:text-blue-500 text-lg"
            >
                {mainButtonTitle}
            </button>

            <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: isOpen ? "auto" : 0, opacity: isOpen ? 1 : 0 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="absolute left-[-0px] top-0 w-[130px] h-[50px] bg-[#F5DEB3] border-2 border-black rounded-3xl overflow-hidden shadow-lg"
            >
                <div className="flex flex-col items-center text-black font-bold text-lg"
                    onMouseEnter={handleMouseEnter}
                    onMouseLeave={handleMouseLeave}
                >
                    <button
                        className="w-[130px] h-[50px] bg-[#F5DEB3] rounded-3xl hover:text-blue-500 text-lg"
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
