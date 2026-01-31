'use client';

import { useCallback, useRef, useState } from "react";

export type ScreenRecorderState = 'idle' | 'recording' | 'stopping';

function pickBestMp4MimeType(): string | null {
  const candidates = [
    'video/mp4;codecs=avc1.42E01E,mp4a.40.2',
    'video/mp4;codecs=avc1.42E01E',
    'video/mp4',
  ];
  for (const candidate of candidates) {
    if (
      typeof (window as any).MediaRecorder !== 'undefined' &&
      (window as any).MediaRecorder.isTypeSupported &&
      (window as any).MediaRecorder.isTypeSupported(candidate)
    ) {
      return candidate;
    }
  }
  return null;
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
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: {
          frameRate: 30
        },
        audio: false
      });
      mediaStreamRef.current = stream;
      chunksRef.current = [];

      const mp4MimeType = pickBestMp4MimeType();
      if (!mp4MimeType) {
        stream.getTracks().forEach((t: MediaStreamTrack) => t.stop());
        const msg =
          "MP4 recording is not supported by this browser's MediaRecorder. Please use a browser that supports 'video/mp4' (often Safari).";
        console.error(msg);
        setError(msg);
        setState('idle');
        return;
      }

      const recorder = new MediaRecorder(stream, { mimeType: mp4MimeType });
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };
      recorder.onstop = () => {
        setState('idle');
      };

      recorder.start(1000);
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
          type: recorder?.mimeType || 'video/mp4'
        });
        if (blob.type && !blob.type.includes("mp4")) {
          console.error("Expected MP4 recording but got:", blob.type);
        }
        stream?.getTracks().forEach((t: MediaStreamTrack) => t.stop());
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
    a.download = filename || `recording-${new Date().toISOString().replace(/[:.]/g, '-')}.mp4`;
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
