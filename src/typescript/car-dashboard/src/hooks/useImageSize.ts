'use client';

import { useEffect, useState } from "react";

export function useImageSize(src: string) {
  const [imageSize, setImageSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    const img = new Image();
    img.src = src;
    img.onload = () => {
      setImageSize({ width: Math.floor(img.width), height: Math.floor(img.height) });
    };
  }, [src]);

  return imageSize;
}
