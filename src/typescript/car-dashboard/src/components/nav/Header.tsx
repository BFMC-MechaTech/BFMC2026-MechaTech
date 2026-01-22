"use client";

import { usePathname } from "next/navigation";
import ButtonsDisplay from "@/components/nav/Buttons";
import Link from "next/link";
import CollapsibleButton from "../CollapsibleButton";
import DownloadButton from "../DownloadButton";
import Timer from "./Timer";
import { useScreenRecorder } from "@/hooks/useScreenRecorder";

function Header() {
  const pathname = usePathname();
  const currentPage = pathname.split("/")[1]
  const screenRecorder = useScreenRecorder();
  const isRecordingOrStopping =
    screenRecorder.state === "recording" || screenRecorder.state === "stopping";

  const handleStartRecording = async () => {
    try {
      await screenRecorder.start();
    } catch (e) {
      console.error("Failed to start screen recording:", e);
    }
  };

  const handleDownloadRecording = async () => {
    try {
      const blob = await screenRecorder.stop();
      if (!blob) return;
      screenRecorder.download(blob);
    } catch (e) {
      console.error("Failed to stop/download screen recording:", e);
    }
  };

  return (
    <header className={`w-full`}>
      <nav className="container flex items-center justify-between py-2 px-4">
        <div className="flex items-center justify-start w-1/3 gap-12">
          <ButtonsDisplay className="relative w-[200px] h-[100px] flex items-center justify-center" />
          <Timer/>
          {currentPage === "logs" ?
            <DownloadButton/> :
            ""
          }
        </div>

        <div className="absolute left-[56.5%] transform -translate-x-1/2">
          <Link href="/">
            <img src="/logo.png" alt="Logo" className="w-[80%]" />
          </Link>
        </div>

        <CollapsibleButton
          mainButtonTitle="PAGES"
          menuContent={
            <>
              <div className="w-full border-t-2 border-black border-dashed"></div>
              <Link href="/" className="py-2 w-full text-center hover:text-blue-500 text-lg">
                DASHBOARD
              </Link>
              <div className="w-full border-t-2 border-black border-dashed"></div>
              <Link href="/logs" className="py-2 w-full text-center hover:text-blue-500 text-lg">
                LOGS
              </Link>
              <div className="w-full border-t-2 border-black border-dashed"></div>
              <button
                type="button"
                className="py-2 w-full text-center hover:text-blue-500 text-lg disabled:opacity-60 disabled:cursor-not-allowed"
                onClick={isRecordingOrStopping ? handleDownloadRecording : handleStartRecording}
                disabled={screenRecorder.state === "stopping"}
                title={
                  screenRecorder.error ??
                  (isRecordingOrStopping
                    ? "Stop recording and download .webm"
                    : "Start screen recording")
                }
              >
                {screenRecorder.state === "stopping"
                  ? "STOPPING..."
                  : isRecordingOrStopping
                    ? "DOWNLOAD RECORDING"
                    : "START RECORDING"}
              </button>
            </>
          }
        />
      </nav>
    </header>
  );
}

export default Header;
