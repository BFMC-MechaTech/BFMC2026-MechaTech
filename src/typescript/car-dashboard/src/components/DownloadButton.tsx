
import config from "@/config";
import React from "react";

const DownloadButton = () => {
  const handleDownload = async () => {
    try {
      const response = await fetch(`http://${config.BACKEND_DOMAIN}:8080/logs/history/save`, {
        method: "GET",
        headers: {
          "Content-Type": "application/octet-stream",
        },
      });

      if (!response.ok) {
        throw new Error("Failed to download file");
      }

      const blob = await response.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      
      const now = new Date();
      const timestamp = now.toISOString().replace(/[:.]/g, "-");

      link.download = `log-${timestamp}.txt`;
      link.click();
    } catch (error) {
      console.error("Error during download:", error);
    }
  };

  return (
    <button 
      className="w-full h-full rounded-full p-[3%] pb-[5%] bg-[#d9dde5]"
      onClick={handleDownload}
    >
      <div
        className={`w-full h-full rounded-full flex items-center justify-center bg-[#eaa66c]`}
      >
        <span className="text-white font-semibold text-xl select-none">
          DOWNLOAD
        </span>
      </div>
    </button>
  );
};

export default DownloadButton;
