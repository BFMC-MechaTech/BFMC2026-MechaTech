"use client";

import CarDisplay from "./dashboard/Car";
import ImageDisplay from "./dashboard/Image";
import MapDisplay from "./dashboard/Map";
import { useState } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Sensor } from "@/model/Sensor";
import Spidometer from "@/components/Spidometer";
import { FILTER_COEF, SENSORS } from "@/constant/SensorsConstants";
import Header from "@/components/nav/Header";
import { orbitron } from "@/fonts";
import Link from "next/link";
import CollapsibleButton from "@/components/CollapsibleButton";
import { useScreenRecorder } from "@/hooks/useScreenRecorder";
import ButtonsDisplay from "@/components/nav/Buttons";

const Dashboard: React.FC = () => {
  const [sensorData, setSensorData] = useState<Map<string, string>>(new Map());

  useSubscribeToTopic("/topic/sensors", (message) => {
    const sensor: Sensor = JSON.parse(message.body);
  
    setSensorData((prevSensors) => {
      const updatedSensors = new Map(prevSensors);
      const currentValue = Number(prevSensors.get(sensor.sensorName) ?? 0);
  
      if (sensor.sensorName === SENSORS.APPLIED_STEERING.NAME || sensor.sensorName === SENSORS.SPEED.NAME) {
        updatedSensors.set(
          sensor.sensorName,
          Math.round((Number(sensor.value) - currentValue) * FILTER_COEF).toString()
        );
      } else {
        updatedSensors.set(sensor.sensorName, sensor.value.toString());
      }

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
          <Header batteryLevel={sensorData.get(SENSORS.BATTERY_LEVEL.NAME) ?? "0"} />

          <div className="flex flex-1 justify-center items-center flex-col mx-16">
            <div className="p-[30px] bg-[#036c92] rounded-[35px] w-full flex z-0">
              <div className="bg-[#feab69] rounded-[30px] px-[25px] py-[30px] w-full flex">
                <div className="rounded-[20px] w-full flex overflow-hidden">
                  <ImageDisplay />
                </div>
              </div>
            </div>
            <div className="h-full flex justify-center items-center -mt-5">
              <img
                src="/monitor-holder.png"
                alt="Additional display"
                className="h-auto w-[280px]"
              />
            </div>
          </div>
        </div>

        {/* Right container */}
        <div className="w-[35%] flex flex-col h-full">

          {/* TOP WRAPPED SECTION (with background) */}
          <div className="flex flex-col gap-4 bg-white/15 rounded-3xl h-full mb-14 p-4 h-[75%]">

            {/* Top grid */}
            <div className="grid grid-cols-[70%_30%] h-[70%] gap-3">
              <div className="flex justify-center items-center w-full h-full max-h-[450px] max-w-[450px]">
                <div className="bg-[#feab69] rounded-[25px] p-[15px] flex w-full h-full">
                  <div className="rounded-[20px] flex overflow-hidden w-full h-full">
                    <MapDisplay sensorsData={sensorData} />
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
            <div className="grid grid-cols-2 gap-4 items-center h-[30%]">

              {/* Sensor */}
              <div className="flex items-center w-full">
  
                {/* LEFT — Image (50%) */}
                <div className="w-1/2 flex justify-center">
                  <img
                    src={SENSORS.APPLIED_STEERING.URL!}
                    alt={`${SENSORS.APPLIED_STEERING.NAME} sensor`}
                    className="h-full w-full"
                    style={{
                      transform: `rotate(${sensorData.get(SENSORS.APPLIED_STEERING.NAME) || 0}deg)`
                    }}
                  />
                </div>

                {/* RIGHT — Text (50%) */}
                <div className="w-1/2 flex justify-end">
                  <p
                    className={`
                      text-white font-bold text-[30px] leading-none
                      ${orbitron.className}
                    `}
                  >
                    {sensorData.get(SENSORS.APPLIED_STEERING.NAME) ?? 0}
                    {SENSORS.APPLIED_STEERING.UNIT}
                  </p>
                </div>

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
          <div className="flex justify-end h-[25%]">
            <div className="w-[77%] flex items-center justify-center bg-white rounded-3xl pt-4 pr-8 mb-12">
              <Spidometer
                sensorValue={Number(sensorData?.get(SENSORS.SPEED.NAME) ?? 0)}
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
