import ctypes
import math
import struct
import threading
import time
import pygame
import sdl2
import serial

# --- SERIAL SETUP ---
SERIAL_PORT = "COM15"  # Replace with your actual COM port
BAUD_RATE = 115200
ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.001)

# --- SHARED STATE FOR UI ---
state = {
    "gear_idx": 0,
    "pitch": 0.0,
    "roll": 0.0,
    "yaw": 0.0,
}
state_lock = threading.Lock()

GEARS = ["P", "R", "N", "D"]


# --- BACKGROUND HARDWARE & SERIAL WORKER THREAD ---
def serial_worker():
    # Initialize SDL2 GameController and Sensor subsystems independently in this thread
    sdl2.SDL_Init(sdl2.SDL_INIT_GAMECONTROLLER | sdl2.SDL_INIT_SENSOR)

    if sdl2.SDL_NumJoysticks() == 0:
        print("Worker Thread: No controllers found via SDL2!")
        return

    controller = sdl2.SDL_GameControllerOpen(0)
    if not controller:
        print("Worker Thread: Failed to open controller!")
        return

    # Enable Joy-Con hardware sensors
    sdl2.SDL_GameControllerSetSensorEnabled(
        controller, sdl2.SDL_SENSOR_GYRO, sdl2.SDL_TRUE
    )
    sdl2.SDL_GameControllerSetSensorEnabled(
        controller, sdl2.SDL_SENSOR_ACCEL, sdl2.SDL_TRUE
    )

    gyro_data = (ctypes.c_float * 3)()
    accel_data = (ctypes.c_float * 3)()

    gear_idx = 0
    stick_neutral = True
    angles = [0.0, 0.0, 0.0]
    last_time = time.perf_counter()

    print("Background Hardware Sensor & Serial Streamer Active (50Hz)...")

    while True:
        try:
            sdl2.SDL_GameControllerUpdate()

            now = time.perf_counter()
            dt = now - last_time
            last_time = now
            if dt <= 0:
                dt = 0.02

            # Read Analog Sticks (-32767 to 32767 normalized to -100 to 100)
            raw_lx = sdl2.SDL_GameControllerGetAxis(
                controller, sdl2.SDL_CONTROLLER_AXIS_LEFTX
            ) / 32767.0
            raw_ly = sdl2.SDL_GameControllerGetAxis(
                controller, sdl2.SDL_CONTROLLER_AXIS_LEFTY
            ) / 32767.0
            raw_rx = sdl2.SDL_GameControllerGetAxis(
                controller, sdl2.SDL_CONTROLLER_AXIS_RIGHTX
            ) / 32767.0
            raw_ry = sdl2.SDL_GameControllerGetAxis(
                controller, sdl2.SDL_CONTROLLER_AXIS_RIGHTY
            ) / 32767.0

            deadzone = 0.08
            lx_val = round(raw_lx, 2) if abs(raw_lx) > deadzone else 0.0
            ly_val = round(raw_ly, 2) if abs(raw_ly) > deadzone else 0.0
            rx_val = round(raw_rx, 2) if abs(raw_rx) > deadzone else 0.0
            ry_val = round(raw_ry, 2) if abs(raw_ry) > deadzone else 0.0

            # --- GEAR SHIFT LOGIC (Left Stick Y-Axis) ---
            if ly_val < -0.6 and stick_neutral:
                gear_idx = max(0, gear_idx - 1)
                stick_neutral = False
            elif ly_val > 0.6 and stick_neutral:
                gear_idx = min(len(GEARS) - 1, gear_idx + 1)
                stick_neutral = False
            elif abs(ly_val) < 0.2:
                stick_neutral = True

            lx = int(lx_val * 100)
            ly = int(-ly_val * 100)
            rx = int(rx_val * 100)
            ry = int(-ry_val * 100)

            # --- BUTTON BITMASK ---
            button_mask = 0
            SWITCH_BUTTONS = {
                sdl2.SDL_CONTROLLER_BUTTON_A: 0,
                sdl2.SDL_CONTROLLER_BUTTON_B: 1,
                sdl2.SDL_CONTROLLER_BUTTON_X: 2,
                sdl2.SDL_CONTROLLER_BUTTON_Y: 3,
                sdl2.SDL_CONTROLLER_BUTTON_BACK: 4,
                sdl2.SDL_CONTROLLER_BUTTON_GUIDE: 5,
                sdl2.SDL_CONTROLLER_BUTTON_START: 6,
                sdl2.SDL_CONTROLLER_BUTTON_LEFTSHOULDER: 7,
                sdl2.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER: 8,
                sdl2.SDL_CONTROLLER_BUTTON_DPAD_UP: 9,
                sdl2.SDL_CONTROLLER_BUTTON_DPAD_DOWN: 10,
                sdl2.SDL_CONTROLLER_BUTTON_DPAD_LEFT: 11,
                sdl2.SDL_CONTROLLER_BUTTON_DPAD_RIGHT: 12,
            }
            for btn_id, bit_pos in SWITCH_BUTTONS.items():
                if sdl2.SDL_GameControllerGetButton(controller, btn_id):
                    button_mask |= 1 << bit_pos

            if (
                sdl2.SDL_GameControllerGetAxis(
                    controller, sdl2.SDL_CONTROLLER_AXIS_TRIGGERLEFT
                )
                > 16000
            ):
                button_mask |= 1 << 13
            if (
                sdl2.SDL_GameControllerGetAxis(
                    controller, sdl2.SDL_CONTROLLER_AXIS_TRIGGERRIGHT
                )
                > 16000
            ):
                button_mask |= 1 << 14

            # --- TRUE HARDWARE GYRO & ACCEL SENSOR FUSION ---
            has_gyro = (
                sdl2.SDL_GameControllerGetSensorData(
                    controller, sdl2.SDL_SENSOR_GYRO, gyro_data, 3
                )
                == 0
            )
            has_accel = (
                sdl2.SDL_GameControllerGetSensorData(
                    controller, sdl2.SDL_SENSOR_ACCEL, accel_data, 3
                )
                == 0
            )

            if has_gyro:
                gx, gy, gz = [
                    math.degrees(g) if abs(math.degrees(g)) > 0.4 else 0.0
                    for g in gyro_data
                ]
                gyro_pitch_step = gx * dt
                gyro_yaw_step = -gy * dt
                gyro_roll_step = -gz * dt

                if has_accel:
                    ax, ay, az = accel_data[0], accel_data[1], accel_data[2]
                    accel_pitch = -math.degrees(
                        math.atan2(az, math.sqrt(ax**2 + ay**2))
                    )
                    accel_roll = math.degrees(
                        math.atan2(-ax, math.sqrt(ay**2 + az**2))
                    )

                    pitch_error = (
                        (
                            accel_pitch
                            - (angles[0] + gyro_pitch_step)
                            + 180
                        )
                        % 360
                    ) - 180
                    roll_error = (
                        (
                            accel_roll
                            - (angles[2] + gyro_roll_step)
                            + 180
                        )
                        % 360
                    ) - 180

                    angles[0] += gyro_pitch_step + 0.05 * pitch_error
                    angles[1] += gyro_yaw_step
                    angles[2] += gyro_roll_step + 0.05 * roll_error
                else:
                    angles[0] += gyro_pitch_step
                    angles[1] += gyro_yaw_step
                    angles[2] += gyro_roll_step

            # Reset gyro orientation if Start button (+) is pressed
            if sdl2.SDL_GameControllerGetButton(
                controller, sdl2.SDL_CONTROLLER_BUTTON_START
            ):
                angles = [0.0, 0.0, 0.0]

            p_int = int(angles[0] * 10)
            y_int = int(angles[1] * 10)
            r_int = int(angles[2] * 10)

            # --- PACK & SEND 14-BYTE PACKET (0xAA Header + 13-Byte Payload) ---
            payload = struct.pack(
                "<bbbbHhhhb",
                lx,
                ly,
                rx,
                ry,
                button_mask,
                p_int,
                y_int,
                r_int,
                gear_idx,
            )
            packet = b'\xaa' + payload
            ser.write(packet)

            # Update shared state for UI thread
            with state_lock:
                state["gear_idx"] = gear_idx

            time.sleep(0.02)  # 50Hz hardware loop

        except Exception as e:
            print(f"Error in sensor worker: {e}")
            break

    sdl2.SDL_GameControllerClose(controller)
    sdl2.SDL_Quit()


# --- START BACKGROUND HARDWARE THREAD ---
worker_thread = threading.Thread(target=serial_worker, daemon=True)
worker_thread.start()


# --- MAIN THREAD: PYGAME UI RENDERER ---
pygame.init()
WIDTH, HEIGHT = 350, 420
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("RC Simulator - Virtual Shifter")
font = pygame.font.Font(None, 36)
font_large = pygame.font.Font(None, 48)
clock = pygame.time.Clock()

print("Pygame UI Thread Active...")

try:
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        with state_lock:
            current_gear_idx = state["gear_idx"]

        # --- RENDER VIRTUAL SHIFTER UI ---
        screen.fill((25, 25, 30))

        title_text = font.render("TRANSMISSION", True, (150, 150, 160))
        screen.blit(title_text, (20, 20))

        track_x = 180
        text_x = 100
        start_y = 70
        spacing = 45

        pygame.draw.rect(
            screen,
            (40, 40, 45),
            (track_x - 95, start_y - 10, 30, len(GEARS) * spacing),
            border_radius=10,
        )

        for i, gear in enumerate(GEARS):
            y_pos = start_y + (i * spacing)

            if i == current_gear_idx:
                color = (0, 255, 128)
                text_surface = font_large.render(gear, True, color)
                pygame.draw.circle(
                    screen, (0, 255, 128), (track_x - 20, y_pos + 12), 12
                )
                pygame.draw.line(
                    screen,
                    (0, 255, 128),
                    (track_x - 20, y_pos + 12),
                    (track_x - 60, y_pos + 12),
                    4,
                )
            else:
                color = (100, 100, 110)
                text_surface = font.render(gear, True, color)

            screen.blit(
                text_surface, (text_x - text_surface.get_width() // 2, y_pos)
            )

        pygame.display.flip()
        clock.tick(60)

except KeyboardInterrupt:
    print("Stopping...")
finally:
    ser.close()
    pygame.quit()
