'use client';

import config from "@/config";
import React, { useEffect, useRef } from 'react';

const VideoStream: React.FC = () => {
    const videoRef = useRef<HTMLVideoElement>(null);
    const peerConnection = useRef<RTCPeerConnection | null>(null);

    useEffect(() => {
        const ws = new WebSocket(`ws://${config.BACKEND_DOMAIN}:8080/message`);

        ws.onmessage = async (message) => {
            const data = JSON.parse(message.data);
            if (data.sdp) {
                await peerConnection.current?.setRemoteDescription(new RTCSessionDescription(data.sdp));
                if (data.sdp.type === 'offer') {
                    const answer = await peerConnection.current?.createAnswer();
                    await peerConnection.current?.setLocalDescription(answer!);
                    ws.send(JSON.stringify({ sdp: answer }));
                }
            }
        };

        peerConnection.current = new RTCPeerConnection();

        peerConnection.current.ontrack = (event) => {
            if (videoRef.current) {
                videoRef.current.srcObject = event.streams[0];
            }
        };

        peerConnection.current.onicecandidate = (event) => {
            if (event.candidate) {
                ws.send(JSON.stringify({ ice: event.candidate }));
            }
        };

        return () => {
            ws.close();
        };
    }, []);

    return <video ref={videoRef} autoPlay playsInline style={{ width: '100%', height: 'auto' }} />;
};

export default VideoStream;
