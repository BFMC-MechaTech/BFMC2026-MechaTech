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

  return (
    <main className="flex flex-col items-center justify-between w-full h-screen py-4">
      <div className="flex flex-col items-center gap-8 w-full h-full">
        <div className="flex justify-center w-full min-h-[50%] gap-16 px-4">
          <CardImageContainer containerClassName="bg-[#323232]" secondContainerClassName="w-auto">
            <ImageDisplay/>
          </CardImageContainer>
          <CardImageContainer containerClassName="bg-[#323232]" secondContainerClassName="w-auto">
            <MapDisplay sensorsData={sensorData}/>
          </CardImageContainer>
        </div>

        <div className="flex justify-center w-full h-1/6 gap-16 px-4">
          <div className="flex flex-col gap-[8px]">
            <CardSensorContainer className="bg-[#73A292]">
              <div className="w-full px-2">
                <div className="flex flex-row items-center justify-between gap-24 h-full">
                  <div className="flex items-center justify-center h-full">
                    <img
                      src={SENSORS.BATTERY_LEVEL.URL}
                      alt={`${SENSORS.BATTERY_LEVEL.NAME} sensor`}
                      className="w-full h-[30px] object-contain"
                    />
                  </div>
                  <p className="font-bold text-s">{sensorData.get(SENSORS.BATTERY_LEVEL.NAME) || "0"}{SENSORS.BATTERY_LEVEL.UNIT}</p>
                </div>
              </div>
            </CardSensorContainer>

            <CardSensorContainer className="bg-[#DCD4AB]">
              <div className="w-full px-2">
                <div className="flex flex-row items-center justify-between gap-24 h-full">
                  <div className="flex items-center justify-center h-full">
                    <img
                      src={SENSORS.APPLIED_STEERING.URL}
                      alt={`${SENSORS.APPLIED_STEERING.NAME} sensor`}
                      className="w-full h-[30px] object-contain"
                      style={{
                        transform: `rotate(${sensorData.get(SENSORS.APPLIED_STEERING.NAME) || 0}deg)`
                      }}
                    />
                  </div>
                  <p className="font-bold text-s">{sensorData.get(SENSORS.APPLIED_STEERING.NAME) || "0"}{SENSORS.APPLIED_STEERING.UNIT}</p>
                </div>
              </div>
            </CardSensorContainer>
          </div>

          <Spidometer sensorValue={Number(sensorData?.get("measured speed") ?? 0)} className="flex"/>

          <div className="flex items-center justify-center min-w-[200px]">
            <CarDisplay sensorsData={sensorData}/>
          </div>
        </div>
      </div>
    </main>
  );
};

export default Dashboard;
