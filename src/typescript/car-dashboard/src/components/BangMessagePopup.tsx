"use client";

import { useEffect, useRef, useState } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { BangMessage } from "@/model/BangMessage";

const HIDE_DELAY_MS = 4000;
const MAX_TOASTS = 3;
type Toast = { id: number; message: string };

const BangMessagePopup: React.FC = () => {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const nextToastIdRef = useRef(0);
  const hideTimeoutsRef = useRef<Map<number, ReturnType<typeof setTimeout>>>(new Map());

  useSubscribeToTopic("/topic/bang-messages", (stompMessage) => {
    const payload: BangMessage = JSON.parse(stompMessage.body);
    const receivedMessage = payload?.message?.trim();
    if (!receivedMessage) return;

    const toastId = ++nextToastIdRef.current;
    setToasts((prevToasts) => {
      const nextToasts = [...prevToasts, { id: toastId, message: receivedMessage }];
      const removedToasts = nextToasts.slice(0, Math.max(0, nextToasts.length - MAX_TOASTS));
      removedToasts.forEach((toast) => {
        const timeoutRef = hideTimeoutsRef.current.get(toast.id);
        if (timeoutRef) {
          clearTimeout(timeoutRef);
          hideTimeoutsRef.current.delete(toast.id);
        }
      });
      return nextToasts.slice(-MAX_TOASTS);
    });

    const hideTimeout = setTimeout(() => {
      setToasts((prevToasts) => prevToasts.filter((toast) => toast.id !== toastId));
      hideTimeoutsRef.current.delete(toastId);
    }, HIDE_DELAY_MS);
    hideTimeoutsRef.current.set(toastId, hideTimeout);
  });

  useEffect(() => {
    return () => {
      hideTimeoutsRef.current.forEach((timeoutRef) => clearTimeout(timeoutRef));
      hideTimeoutsRef.current.clear();
    };
  }, []);

  return (
    <div aria-live="polite" className="pointer-events-none absolute bottom-8 left-8 z-50 w-[28rem] max-w-[45vw] space-y-2">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="rounded-lg border border-black/20 bg-[#fd421b] px-4 py-3 text-center text-sm font-semibold text-black shadow-lg whitespace-pre-wrap break-words"
        >
          {toast.message}
        </div>
      ))}
    </div>
  );
};

export default BangMessagePopup;
