'use client';

import { useCallback, useRef, useState } from "react";

export type ScreenRecorderState = 'idle' | 'recording' | 'stopping';

function pickBestMimeType(): string {
  const candidates = [
    'video/webm;codecs=vp9',
    'video/webm;codecs=vp8',
    'video/webm'
  ];
  for (const c of candidates) {
    // Some browsers require MediaRecorder to exist before isTypeSupported is available.
    if (typeof (window as any).MediaRecorder !== 'undefined' &&
        (window as any).MediaRecorder.isTypeSupported &&
        (window as any).MediaRecorder.isTypeSupported(c)) {
      return c;
    }
  }
  return 'video/webm';
}

export function useScreenRecorder() {
  const [state, setState] = useState<ScreenRecorderState>('idle');
  const [error, setError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const start = useCallback(async () => {
    if (state === 'recording') return;
    setError(null);
    try {
      // Prompts the user to choose which screen/tab/window to capture.
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: {
          frameRate: 30
        },
        audio: false
      });
      mediaStreamRef.current = stream;
      chunksRef.current = [];

      const mimeType = pickBestMimeType();
      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };
      recorder.onstop = () => {
        setState('idle');
      };

      recorder.start(1000); // collect data in 1s chunks
      setState('recording');
    } catch (e: any) {
      setError(e?.message ?? 'Failed to start screen recording');
      setState('idle');
    }
  }, [state]);

  const stop = useCallback(async (): Promise<Blob | null> => {
    if (state !== 'recording') return null;
    setState('stopping');
    const recorder = mediaRecorderRef.current;
    const stream = mediaStreamRef.current;

    return new Promise<Blob | null>((resolve) => {
      const finalize = () => {
        const blob = new Blob(chunksRef.current, {
          type: recorder?.mimeType || 'video/webm'
        });
        // Stop all tracks to release the picker indicator
        stream?.getTracks().forEach(t => t.stop());
        mediaRecorderRef.current = null;
        mediaStreamRef.current = null;
        chunksRef.current = [];
        setState('idle');
        resolve(blob);
      };

      if (recorder && recorder.state !== 'inactive') {
        recorder.onstop = finalize;
        recorder.stop();
      } else {
        finalize();
      }
    });
  }, [state]);

  const download = useCallback((blob: Blob, filename?: string) => {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename || `recording-${new Date().toISOString().replace(/[:.]/g, '-')}.webm`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }, 0);
  }, []);

  return {
    start,
    stop,
    download,
    state,
    error
  };
}
