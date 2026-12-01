# BFMC2026 - MechaTech

Software and hardware solution for autonomous car at BFMC2026.

## System architecture

```mermaid
flowchart LR
    subgraph car["Vehicle"]
        cameras["RGB and RealSense depth cameras"]
        sensors["IMU, encoder, ToF and battery sensing"]
        onboard["Onboard autonomy (Python)"]
        nucleo["STM32 Nucleo (C++ / FreeRTOS)"]
        actuators["Steering servo, motor ESC and beeper"]

        cameras --> onboard
        sensors --> nucleo
        onboard <-->|USB serial| nucleo
        nucleo --> actuators
    end

    onboard <-->|STOMP over WebSocket| backend["MechaTech backend (Spring Boot)"]
    backend <-->|STOMP over WebSocket and HTTP| dashboard["Operator dashboard (Next.js)"]
    onboard <-->|TCP| traffic["BFMC traffic server"]
    lights["BFMC traffic lights"] -->|UDP broadcasts| onboard
```

The project design diagram shows the individual sensing, driving, and monitoring functions. [Detailed architecture diagram](monitoring/Architecture.pdf)

### Onboard driving

1. **Startup.** The Python entry point initializes the shared hardware and communications components, starts the camera stream, and waits for the dashboard's `START` command. It then uses BFMC position data to plan a route onto the main track, with a predefined route as a fallback if startup localization fails. [Entry point](src/python/main.py) · [Startup localization](src/python/localization/Localization.py)
2. **Perception and localization.** RGB frames feed lane, stop-line, and roundabout-exit tracking. The YOLO detector runs a TensorRT engine and uses depth data to help validate and locate objects. A bicycle model estimates the car's pose from speed, steering, and IMU feedback, and a position corrector uses the track graph. [Perception](src/python/perception/) · [Localization](src/python/localization/)
3. **Driving decisions.** The operator loop combines perception, pose, and the planned route to follow lanes and select behaviours for intersections, roundabouts, highways, obstacles, overtaking, and parking. It sends steering and speed commands through the serial interface. [Operator loop](src/python/decisive/OperationalFlow.py) · [Motion behaviours](src/python/motion/)
4. **Actuation and feedback.** The STM32 Nucleo F401RE firmware drives the steering servo, motor electronic speed controller (ESC), and beeper. It runs encoder-based speed control and returns applied steering, speed, orientation, battery level, and time-of-flight (ToF) distances to Python. [Nucleo firmware](src/C++/Embedded%20Nucleo/) · [Serial protocol](src/python/connectivity/serial_communication/CommunicationProtocol.md)

### Network interfaces

| Connection | Data exchanged |
| --- | --- |
| Car ↔ MechaTech backend | The car discovers the backend on UDP port `9001` and connects via STOMP over WebSocket at `/ws`. It publishes camera frames, sensor readings, car and route coordinates, detected road objects, and logs. It receives start, pause, stop, and manual driving commands. [Car-side connectivity](src/python/connectivity/server_communication/) |
| Dashboard ↔ MechaTech backend | The operator monitors the camera, track map, and telemetry and can send manual keyboard commands while paused. The browser uses STOMP for live updates and HTTP for log history, export, and filter settings. [Dashboard](src/typescript/car-dashboard/) · [Backend](src/java/BFMC2025-Server/) |
| Car ↔ BFMC infrastructure | The car receives startup position fixes over TCP and reports position, heading, speed, and mapped road objects to the BFMC traffic server. A UDP listener receives traffic-light states, which the driving logic can use alongside camera detections. [BFMC clients](src/python/connectivity/server_communication/bosch_server_communication/) |

Docker Compose runs the dashboard on port `3000` and the Spring Boot backend on port `8080`. The backend uses Linux host networking for its UDP discovery broadcasts. [Compose configuration](src/docker-compose.yml)

### Supporting files

- Detector dataset preparation, training, testing, and TensorRT export. [ANN scripts](src/ANN/scripts/)
- CAD models for sensor and electronics mounts and other mechanical parts. [Hardware models](hardware/3Dmodels/)
