import { CanvasCenter } from '@/model/CanvasCenter';
import { useLayoutEffect, useState } from 'react';

function useCenterCanvasResizeAlignment(canvasRef: React.MutableRefObject<HTMLCanvasElement | null>) {
  const [canvasCenter, setCanvasCenter] = useState<CanvasCenter>({ width: 0, height: 0 });

  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const updateCanvasCenter = () => {
      const rect = canvas.getBoundingClientRect();
      
      canvas.width = rect.width;
      canvas.height = rect.height;

      setCanvasCenter({
        width: rect.width / 2,
        height: rect.height / 2,
      });
    };

    updateCanvasCenter();

    const observer = new ResizeObserver(() => {
      updateCanvasCenter();
    });
    observer.observe(canvas);

    return () => observer.disconnect();
  }, [canvasRef]);

  return canvasCenter;
}

export default useCenterCanvasResizeAlignment;
