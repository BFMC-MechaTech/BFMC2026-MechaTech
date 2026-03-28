"use client";

import { useEffect, useRef, useState } from "react";
import { useSubscribeToTopic } from "@/hooks/useSubscribeToTopic";
import { BangMessage } from "@/model/BangMessage";

const HIDE_DELAY_MS = 4000;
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
    setToasts((prevToasts) => [...prevToasts, { id: toastId, message: receivedMessage }]);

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
    <div aria-live="polite" className="pointer-events-none absolute right-4 top-4 z-50 space-y-2">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="max-w-xs rounded-lg border border-white/30 bg-[#0d316b]/90 px-4 py-3 text-sm font-semibold text-white shadow-lg"
        >
          {toast.message}
        </div>
      ))}
    </div>
  );
};

export default BangMessagePopup;
