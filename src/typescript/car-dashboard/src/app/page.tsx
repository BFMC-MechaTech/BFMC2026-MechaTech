"use client";

import CardImageContainer from "@/components/CardImageContainer";
import CarDisplay from "./dashboard/Car";
import ImageDisplay from "./dashboard/Image";
import MapDisplay from "./dashboard/Map";
import CardSensorContainer from "@/components/CardSensorContainer";
import { useState } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Sensor } from "@/model/Sensor";
import Spidometer from "@/components/Spidometer";
import { SENSORS } from "@/constant/SensorsConstants";
import Header from "@/components/nav/Header";
import { Orbitron } from "next/font/google";
import Link from "next/link";
import CollapsibleButton from "@/components/CollapsibleButton";
import { usePathname } from "next/navigation";
import { useScreenRecorder } from "@/hooks/useScreenRecorder";
import ButtonsDisplay from "@/components/nav/Buttons";

const orbitron = Orbitron({ subsets: ["latin"], weight: "500" });

const Dashboard: React.FC = () => {
  const [sensorData, setSensorData] = useState<Map<string, string>>(new Map());

  useSubscribeToTopic("/topic/sensors", (message) => {
    const sensor: Sensor = JSON.parse(message.body);

    setSensorData((prevSensors) => {
      const updatedSensors = new Map(prevSensors);
      updatedSensors.set(
        sensor.sensorName,
        sensor.value.toString()
      );
      return updatedSensors;
    });
  });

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
    <main
      role="main"
      className="flex flex-col w-full h-full px-32 py-16"
    >
      <div className="flex flex-1 w-full gap-4">

        {/* Left container */}
        <div className="w-[65%] flex flex-col gap-4">
          <Header/>

          <div className="flex flex-1 justify-center items-center flex-col">
            <div className="border-[6px] border-white rounded-[20px] w-full flex z-0">
              <div className="bg-[#323232] rounded-[20px] p-[13px] w-full flex">
                <div className="rounded-[13px] w-full flex overflow-hidden">
                  <ImageDisplay />
                </div>
              </div>
            </div>
            <div className="h-full flex justify-center items-center -mt-5">
              <img
                src="/monitor-holder.png"
                alt="Additional display"
                className="h-[190px] w-auto"
              />
            </div>
          </div>
        </div>

        {/* Right container */}
        <div className="w-[35%] flex flex-col">

          {/* TOP WRAPPED SECTION (with background) */}
          <div className="flex flex-col gap-4 bg-white/15 rounded-3xl flex-[4] mb-14 p-4">

            {/* Top grid */}
            <div className="grid grid-cols-[70%_30%] flex-[3] gap-3">
              <div className="flex justify-center items-center w-full h-full">
                <div className="border-[6px] border-white rounded-[20px] flex w-full h-full">
                  <div className="bg-[#323232] rounded-[20px] p-[13px] flex w-full h-full">
                    <div className="rounded-[13px] flex overflow-hidden w-full h-full">
                      <MapDisplay sensorsData={sensorData} />
                    </div>
                  </div>
                </div>
              </div>
              <div className="flex flex-col gap-4 h-full">
                {/* Buttons Display */}
                <ButtonsDisplay className="w-full h-full flex flex-col items-center justify-end flex-1" />

                {/* Collapsible Menu */}
                <div className="flex-1 flex flex-col items-center justify-top">
                  <CollapsibleButton
                    mainButtonTitle="MENU"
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
                </div>
              </div>
            </div>

            {/* Middle row */}
            <div className="grid grid-cols-2 flex-[1] gap-4 items-center">

              {/* Sensor */}
              <div className="flex items-center justify-center w-full gap-12 pb-2">
                <img
                  src={SENSORS.APPLIED_STEERING.URL}
                  alt={`${SENSORS.APPLIED_STEERING.NAME} sensor`}
                  className="h-[110px] w-[110px]"
                  style={{
                    transform: `rotate(${sensorData.get(SENSORS.APPLIED_STEERING.NAME) || 0}deg)`
                  }}
                />

                <p
                  className={`text-white font-bold whitespace-nowrap text-[36.7px] leading-none ${orbitron.className}`}
                >
                  {sensorData.get(SENSORS.APPLIED_STEERING.NAME) || 0}
                  {SENSORS.APPLIED_STEERING.UNIT}
                </p>
              </div>

              {/* Car */}
              <div className="relative w-full h-full">
                <div className="absolute inset-0 flex items-center justify-center">
                  <CarDisplay sensorsData={sensorData} />
                </div>
              </div>

            </div>
          </div>

          {/* BOTTOM SECTION (NO BACKGROUND) */}
          <div className="flex justify-end flex-[1.2]">
            <div className="w-[77%] flex items-center justify-center bg-white rounded-3xl pt-4 pr-8 mb-4">
              <Spidometer
                sensorValue={Number(sensorData?.get("measured speed") ?? 0)}
                className={`w-full h-full ${orbitron.className}`}
              />
            </div>
          </div>
        </div>
      </div>
    </main>
  );
};

export default Dashboard;
