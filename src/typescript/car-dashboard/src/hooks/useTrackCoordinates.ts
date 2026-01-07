import { useEffect, useState } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { Coordinate } from "@/model/Coordinate";

export function useTrackCoordinates() {
  const [trackCoordinates, setTrackCoordinates] = useState<Coordinate[]>([]);

  useEffect(() => {
    setTrackCoordinates([]);
  }, []);

  useSubscribeToTopic("/topic/track/coordinates", (message) => {
    const { coordinates } = JSON.parse(message.body) as { coordinates: Coordinate[] };
    setTrackCoordinates(coordinates ?? []);
  });

  return { trackCoordinates };
}
