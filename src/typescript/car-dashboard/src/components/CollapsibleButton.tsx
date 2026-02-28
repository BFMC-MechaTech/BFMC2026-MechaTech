"use client";

import { useState, ReactNode } from "react";
import { motion } from "framer-motion";
import PillActionButton from "@/components/nav/PillActionButton";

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
            <div
                onMouseEnter={handleMouseEnter}
                onMouseLeave={handleMouseLeave}
                className="w-[130px] h-[50px]"
            >
                <PillActionButton
                    title={mainButtonTitle}
                    onClick={() => undefined}
                    className="w-[130px] h-[50px]"
                    fillClassName="bg-[#eaa66c]"
                />
            </div>

            <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: isOpen ? "auto" : 0, opacity: isOpen ? 1 : 0 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="absolute left-0 top-0 w-[130px] rounded-[28px] bg-[#eaa66c] overflow-hidden shadow-lg border-2 border-[#d9dde5] rounded-3xl"
            >
                <div className="flex flex-col items-center text-black font-bold text-lg"
                    onMouseEnter={handleMouseEnter}
                    onMouseLeave={handleMouseLeave}
                >
                    <button
                        className="w-[130px] h-[50px] bg-[#eaa66c] rounded-3xl hover:text-blue-500 text-lg"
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
