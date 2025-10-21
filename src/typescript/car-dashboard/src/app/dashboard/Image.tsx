'use client';

import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import React, { useState } from "react";

type ImageDisplayProps = {
  className?: string;
};

const ImageDisplay: React.FC<ImageDisplayProps> = ({ className }) => {
  const [image, setImage] = useState<string>("");
  useSubscribeToTopic("/topic/images", (message) => {
    setImage(`data:image/jpeg;base64,${message.body}`);
  });

  return (
    <div className={`relative flex-none aspect-[16/9] h-full`}>
      {image ? (
        <img 
          src={image}
          alt="Fetched from backend" 
          className="w-full h-full object-cover"
        />
      ) : (
        <img 
          src="/imagepng.png"
          alt="Placeholder image"
          className="w-full h-full object-cover"
        />
      )}
    </div>
  );
};

export default ImageDisplay;
