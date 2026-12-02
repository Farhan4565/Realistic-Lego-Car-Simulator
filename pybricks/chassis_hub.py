from pybricks.hubs import TechnicHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio

hub = TechnicHub()
t1 = Motor(Port.A)
#t2 = Motor(Port.B)
st = Motor(Port.D)
radio = BLERadio(observe_channels=[5,6]) # 5 is joy cons, 6 is pedals

st.reset_angle(0)
last_packet = None

# print("Listening for zero-lag Joy-Con stream...")


pwr = 0
reverse = 1
steering_calib = 0
data = [0, 0, 0, 0, [], 0, 0, 0, 0]
calib_once = True
temp = True

while True:
    packet = radio.observe(5)
    pedal_data = radio.observe(6)
    
    # Only process controller/steering packets when a brand-new unique packet arrives
    if packet is not None and packet != last_packet:
        last_packet = packet
        lx, ly, rx, ry, button_mask, pitch, yaw, roll, gear_idx = packet
        active_buttons = [i for i in range(16) if (button_mask & (1 << i))]
        data = [lx, ly, rx, ry, active_buttons, pitch/10, yaw/10, roll/10, gear_idx]

        # Handle button actions only when a fresh packet arrives
        if 1 in data[4]: # A button
            st.reset_angle(0)
            steering_calib = data[6]
        if 2 in data[4]: # B button
            steering_calib = data[6]

        if calib_once:
            steering_calib = data[6]
            calib_once = False

        # Update steering target only when new steering data comes in
        st.run_target(720, max(min(-data[6]+steering_calib, 540), -540), wait=False)

    if pedal_data is not None:
        throttle, brake = pedal_data
        throttle = throttle/50 # Increment pwr by 2
        if throttle < 0.5: throttle = 0
    else:
        throttle = 0
        brake = False

    # Transmission Drive Logic
    if data[8] == 0: # P
        hub.light.on(Color.GREEN)
        temp = True
        pwr = 0
        t1.hold()

    elif data[8] == 1: # R
        if temp:
            hub.light.animate([Color.RED, Color.NONE], 500)
            temp = False
        reverse = -1
        pwr += throttle * reverse * -1 
        pwr = max(min(pwr, 100), -100)
        pwr = round(pwr * 0.995, 3) # Adjusted multiplier for smoother response
        if brake: 
            pwr = round(pwr * 0.95, 3)
        if abs(pwr) < 10:
            t1.hold()
        else:
            t1.dc(pwr)

    elif data[8] == 2: # N
        hub.light.on(Color.WHITE)
        temp = True
        pwr = max(min(pwr, 100), -100)
        pwr = round(pwr * 0.995, 3)
        if brake: 
            pwr = round(pwr * 0.95, 3)
        if abs(pwr) < 10:
            t1.stop()

    elif data[8] == 3: # D
        hub.light.on(Color.BLUE)
        temp = True
        reverse = 1
        pwr += throttle * reverse * -1 
        pwr = max(min(pwr, 100), -100)
        pwr = round(pwr * 0.995, 3) # Adjusted multiplier for smoother response
        if brake: 
            pwr = round(pwr * 0.95, 3)
        if abs(pwr) < 10:
            t1.hold()
        else:
            t1.dc(pwr)

    #print(pwr, brake, throttle, data)
    wait(10)
