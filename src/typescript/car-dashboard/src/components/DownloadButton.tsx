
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
      className="w-40 h-10 bg-[#F5DEB3] border-2 border-black rounded-2xl text-black font-bold hover:text-blue-500 text-lg"
      onClick={handleDownload}
    >DOWNLOAD</button>
  );
};

export default DownloadButton;
