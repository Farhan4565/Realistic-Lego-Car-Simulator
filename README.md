# Realistic-Lego-Car-Simulator
A Lego Car controlled from the Nintendo Switch 2 Joy Cons.

## Overview 
This Robotics Project is how I integrated controls from my Nintendo Switch 2 Joy Cons to a Lego Car to make a very realistic experience to how you would drive a real car. It includes a driving pedal, a steering wheel and a virtual gear shifter, to simulate a real life car driving experience. 

## Technologies used
- Python 
- C++ (Arduino IDE)
- Switch 2 Connect

## Features 
- Working Steering Wheel, Accelerator, Brake and Gear Shifter.
- Car Controls are human sized, but the car is smaller.
- Controls are all Wirelessly communicated using Bluetooth Low Energy (BLE).
- Using the Nintendo Switch 2 Joy Cons as input devices, specifically for the steering wheel and gear shifter.
- Virtual Gear shift interface on my PC.

## How It Works

To bridge modern game controllers with LEGO hardware without lag, the system uses a multi-stage pipeline:

1. **Input Layer:** The Nintendo Switch 2 Joy-Cons connect to the Windows PC via Bluetooth using the "Switch 2 Connect" application, which maps them as an emulated PS5 DualSense controller.
2. **Processing & Telemetry Bridge:** A multi-threaded Python script (`telemetry_bridge.py`) runs on the PC, polling inputs from the controller and performing real-time sensor fusion (gyro/accelerometer tracking) via PySDL2 in a high-priority background thread. It also manages the virtual PRNDL shifter UI state and packs the telemetry into a lightweight 13-byte binary payload (`<bbbbHhhhb`). This Python script also runs `pygame` to show the virtual gear shift interface that updates as I use the Joy Con's joystick to 'shift' between gear positions.
3. **Serial Transmission:** The PC streams this binary packet via USB serial at a stable 50Hz to an intermediary DFROBOT FireBeetle 2 ESP32-S3-WROOM-1-S3 microcontroller.
4. **Wireless LEGO Control:** The DFROBOT FireBeetle 2 ESP32-S3-WROOM-1-S3 broadcasts the telemetry data over Bluetooth Low Energy (BLE) channels. The Pybricks LEGO Hub receives the broadcast, unpacks the byte stream instantly, and commands the motors, steering, and transmission states accordingly.

**Data Flow Architecture:**
`Joy-Cons` → *(Bluetooth)* → `PC (Python Bridge & UI)` → *(Serial)* → `DFROBOT FireBeetle 2 ESP32-S3-WROOM-1-S3` → *(BLE)* → `LEGO Technic Hub`

## Challenges 
I found it challenging to get the communication between my Joy Cons to my Lego Hub to function, since I discovered that direction communication from my PC to the Lego Hub is not compatible since the Lego Hub uses BLE while my PC uses Bluetooth Classic. Therefore, in order to bridge the hardware gap, I discovered that I can make use of my DFROBOT FireBeetle 2 ESP32-S3-WROOM-1-S3's onboard BLE to communicate with my Lego Hub while my PC can communicate with my DFROBOT FireBeetle 2 ESP32-S3-WROOM-1-S3 using Serial at 115200 baud. This solved the hardware problem I faced.

## What I Learned 
I learned to not give up, even if some ideas do not go my way and I should reflect on my failures to get closer to success.

## Future Improvements 
I would try to improve on the communication speed between my DFROBOT FireBeetle 2 ESP32-S3-WROOM-1-S3 and my Lego Hub as I measured it's latency to be the highest, making the connection between the controls and my Lego Car feel rough sometimes.
