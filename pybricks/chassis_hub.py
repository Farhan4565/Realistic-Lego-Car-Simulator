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

last_packet = None

# print("Listening for zero-lag Joy-Con stream...")


pwr = 0
reverse = 1

while True:
    packet = radio.observe(5)
    pedal_data = radio.observe(6)
    
    # Only process when a brand-new unique packet arrives
    if packet is not None and packet != last_packet:
        last_packet = packet
        
        # Unpack all 9 values (added gear_idx at the end)
        lx, ly, rx, ry, button_mask, pitch, yaw, roll, gear_idx = packet
        
        # Convert the bitmask integer into a list of currently held button indices
        active_buttons = [i for i in range(16) if (button_mask & (1 << i))]

        # Include gear_idx in your data list
        data = [lx, ly, rx, ry, active_buttons, pitch/10, yaw/10, roll/10, gear_idx]

        print(data)
    
    else:
        data = [0, 0, 0, 0, [], 0, 0, 0, 0]

    if pedal_data is not None:
        throttle, brake = pedal_data
    else:
        throttle = 0
        brake = False


    # data = [lx[0], ly[1], rx[2], ry[3], [button][4], pitch[5], yaw[6], roll[7], gear_idx[8]]
    # Gear shift index:
    # 0 - P
    # 1 - R
    # 2 - N
    # 3 - D

    # Code 
    if data[8] == 0: # P
        pwr = 0
        t1.hold()
        #t2.hold()

    elif data[8] == 1: # R
        reverse = -1 # flips direction of movement
        pwr = throttle * reverse * -1 # Since the motor spins the opposite way
        t1.dc(pwr)

    elif data[8] == 2: # N
        if abs(pwr) > 5:
            pwr = round(pwr * 0.99, 2)
            t1.dc(pwr)
            #t2.dc(pwr)
        else:
            pwr = 0
            t1.stop()
            #t2.stop()

    elif data[8] == 3: # D
        reverse = 1
        pwr = throttle * reverse * -1 # Since the motor spins the opposite way
        t1.dc(pwr)

    print(pwr)
    
    wait(10) # Fast polling loop on the hub side
