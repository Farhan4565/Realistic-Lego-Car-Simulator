from pybricks.hubs import TechnicHub
from pybricks.pupdevices import Motor, ColorSensor, UltrasonicSensor
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio

hub = TechnicHub()
ble = BLERadio(broadcast_channel=6)
csns = ColorSensor(Port.C)
dsns = UltrasonicSensor(Port.A)

while True:
    throttle = (dsns.distance()-80)*-4
    if csns.color() == Color.RED:
        brake = True
    else: brake = False
    data = [throttle, brake]
    print(data)
    ble.broadcast(data)
    wait(20)

