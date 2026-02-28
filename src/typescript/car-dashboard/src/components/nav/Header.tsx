"use client";

import Link from "next/link";
import Timer from "./Timer";
import { orbitron } from "@/fonts";

type HeaderProps = {
  batteryLevel: string;
};

function Header({ batteryLevel }: HeaderProps) {
  return (
    <header className="w-full">
      <nav className="container flex items-center justify-between py-2 px-8">
        <div className="flex justify-start h-full">
          <Link href="/">
            <img src="/logo.png" alt="Logo" />
          </Link>
        </div>

        <div className="flex flex-col items-center gap-2">
          <div className="w-full flex justify-center">
            <Timer />
          </div>

          <div className={`w-full flex items-center justify-end gap-2 ${orbitron.className}`}>
            <span className="text-white font-bold text-2xl">
              {batteryLevel}
            </span>
            <img
              src="/battery-level.png"
              alt="Icon"
              className="h-12 w-auto object-contain"
            />
          </div>
        </div>
      </nav>
    </header>
  );
}

export default Header;
