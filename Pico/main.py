import board
import busio
import digitalio
import time
import asyncio
from adafruit_mcp2515 import MCP2515
from adafruit_mcp2515.canio import Listener
from adafruit_mcp2515.canio import Match
from adafruit_hid.keycode import Keycode
from hal2 import *

# light sensor
#import adafruit_bh1750
#import busio
#i2c = busio.I2C(board.GP21, board.GP20)
#sensor = None #adafruit_bh1750.BH1750(i2c)

#sleep things
last_can=time.monotonic()
is_shutting_down = False 

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

#can setup, speed should be 250000 for our car
#cs pin is gp17, spi  is gp18, mosi is gp19, miso is gp16
cs = digitalio.DigitalInOut(board.GP17)
spi = busio.SPI(board.GP18, MOSI=board.GP19, MISO=board.GP16)
mcp = MCP2515(spi, cs, baudrate=250000)

filter_rules = [
    #added the address of the indicator stalk, but not sure about that, if it doent work, remove "0x000c,"
    #from the next line and hopefully things are back to normal.
    Match(0x404066, 0x000c, extended=True)
]
listener = mcp.listen(matches=filter_rules,timeout=0.1)

#uart setup for screen serial, speed should be 2400 for our car
uart = busio.UART(board.GP0, board.GP1, baudrate=2400)
print("Listening for CAN messages...")

#relays and inputs setup, video, power, acc, rev
power_relay = digitalio.DigitalInOut(board.GP2)
power_relay.direction = digitalio.Direction.OUTPUT
video_relay = digitalio.DigitalInOut(board.GP5)
video_relay.direction = digitalio.Direction.OUTPUT
acc_key = digitalio.DigitalInOut(board.GP3)
acc_key.direction = digitalio.Direction.INPUT
acc_key.pull = digitalio.Pull.UP
rev_light = digitalio.DigitalInOut(board.GP4)
rev_light.direction = digitalio.Direction.INPUT
rev_light.pull = digitalio.Pull.UP

#basic screen things, screen up, down, brightness, and mode, current is ntsc because the reverse camera
#1st byte should be 0x4C for NTSC, 0x45 for PAL, third byte is the write byte, 0x83
brightness=[0x20, 0x61, 0x62, 0x23, 0x64, 0x25, 0x26, 0x67, 0x68, 0x29, 0x2A, 0x2C, 0x6B, 0x6D, 0x6E, 0x2F]
#the list is byte for byte the same as Volve's brightness_levels[] (Volve.ino:19).
#Volve feeds it 0-13 from the can +2, so the range a real RTI uses is 2..15.
screen_level=15                        # start at max, same as the old code did
screen_level_min=2                     # set to 0 if you want the two darkest steps too
screen_level_max=len(brightness)-1     # 15

async def screen_open():
    while True:
        if acc_key.value==False:
            level=screen_level
            uart.write(bytes([0x4C]))
            await asyncio.sleep(0.1)
            uart.write(bytes([brightness[level]]))
            await asyncio.sleep(0.1)
            uart.write(bytes([0x83]))
            await asyncio.sleep(0.1)
        else:
            await asyncio.sleep(0.1)

async def screen_close():
    #hopefully closes the screen on command, but may just break the whole code.
    while True:
        uart.write(bytes([0x00]))
        await asyncio.sleep(0.1)

async def rev_cam_switching():
    while True:
        if rev_light.value == False:
            video_relay.value = True
            last_rev=time.monotonic()
        else:
            video_relay.value = False
        await asyncio.sleep(0.05)

#the part that checks the can for media buttons
async def media_buttons():
    global last_can, is_shutting_down, screen_level
    #default button states, all should be false here
    right_arrow=False
    left_arrow=False
    yes_btn=False
    no_btn=False
    cruise_btn=False
    cruise_resume_btn=False
    cruise_off_btn=False
    cruise_plus_btn=False
    cruise_minus_btn=False
    volume_up_btn=False
    volume_down_btn=False
    dpad_enter_btn=False
    dpad_back_btn=False
    dpad_up_btn=False
    dpad_down_btn=False
    dpad_right_btn=False
    dpad_left_btn=False
    indicator_left=False
    indicator_right=False
    repeat_at=time.monotonic()
    while True:
        msg = listener.receive()
        if msg is not None:
            last_can=time.monotonic()
            if power_relay.value==False:
                power_relay.value=True
                dbg_led.value=True
                time.sleep(3)
                hid_start()
            led.value=True
            #print(f"ID: {hex(msg.id)} Data: {msg.data} Ext: {msg.extended}")
            if msg.id==0x404066:
                cmd=msg.data.hex()[-6:]
                if cmd=="40407d":
                    if not right_arrow:
                        print("Right arrow pressed!")
                        hid_press(Keycode.N)
                        right_arrow=True
                if cmd=="40407e":
                    if not left_arrow:
                        print("Left arrow pressed!")
                        hid_press(Keycode.V)
                        left_arrow=True
                if cmd=="40406f":
                    if not yes_btn:
                        print("'Yes' button pressed!")
                        if screen_level<screen_level_max:
                            screen_level=screen_level+1
                        yes_btn=True
                if cmd=="40405f":
                    if not no_btn:
                        print("'No' button pressed!")
                        if screen_level>screen_level_min:
                            screen_level=screen_level-1
                        no_btn=True
                if cmd=="41407f":
                    if not cruise_btn:
                        print("Cruise button pressed!")
                        cruise_btn=True
                if cmd=="48407f":
                    if not cruise_resume_btn:
                        print("Cruise resume button pressed!")
                        cruise_resume_btn=True
                if cmd=="50407f":
                    if not cruise_off_btn:
                        print("Cruise off button pressed!")
                        cruise_off_btn=True
                if cmd=="42407f":
                    if not cruise_plus_btn:
                        print("Cruise plus button pressed!")
                        cruise_plus_btn=True
                if cmd=="44407f":
                    if not cruise_minus_btn:
                        print("Cruise minus button pressed!")
                        cruise_minus_btn=True
                if cmd=="404077":
                    if not volume_up_btn:
                        print("Cruise minus button pressed!")
                        volume_up_btn=True
                if cmd=="40407b":
                    if not volume_down_btn:
                        print("Cruise minus button pressed!")
                        volume_down_btn=True
                if cmd=="40607f":
                    if not dpad_enter_btn:
                        print("DPAD enter button pressed!")
                        hid_press(Keycode.ENTER)
                        dpad_enter_btn=True
                if cmd=="40507f":
                    if not dpad_back_btn:
                        print("DPAD back button pressed!")
                        hid_press(Keycode.ESCAPE)
                        dpad_back_btn=True
                if cmd=="40487f":
                    if not dpad_up_btn:
                        print("DPAD up button pressed!")
                        dpad_up_btn=True
                        hid_press(Keycode.UP_ARROW)
                if cmd=="40447f":
                    if not dpad_down_btn:
                        print("DPAD down button pressed!")
                        dpad_down_btn=True
                        hid_press(Keycode.DOWN_ARROW)
                if cmd=="40417f":
                    if not dpad_right_btn:
                        print("DPAD right button pressed!")
                        dpad_right_btn=True
                        hid_press(Keycode.TWO)
                        repeat_at=time.monotonic()+0.3
                    else:
                        if time.monotonic()>repeat_at:
                            hid_press(Keycode.TWO)
                            repeat_at=time.monotonic()+0.05
                if cmd=="40427f":
                    if not dpad_left_btn:
                        print("DPAD left button pressed!")
                        dpad_left_btn=True
                        hid_press(Keycode.ONE)
                        repeat_at=time.monotonic()+0.3
                    else:
                        if time.monotonic()>repeat_at:
                            hid_press(Keycode.ONE)
                            repeat_at=time.monotonic()+0.05
                if cmd=="40407f":
                    right_arrow=False
                    left_arrow=False
                    yes_btn=False
                    no_btn=False
                    cruise_btn=False
                    cruise_resume_btn=False
                    cruise_off_btn=False
                    cruise_plus_btn=False
                    cruise_minus_btn=False
                    volume_up_btn=False
                    volume_down_btn=False
                    dpad_enter_btn=False
                    dpad_back_btn=False
                    dpad_up_btn=False
                    dpad_down_btn=False
                    dpad_right_btn=False
                    dpad_left_btn=False
            #trying to read the indicator stalk, with the newly added, non-tested filter rule
            #maybe i need to change the filter somehow, it probably won't work
            #note to self: worth redoing the can sniffing for the indicator stalks
            #because currently, it is kinda uncertain, read CAN commands txt file to see what i mean.
            if msg.id==0x000c:
                indicator_cmd=msg.data.hex()[-6:]

            if cruise_minus_btn.value==True and volume_down_btn.value==True:
                #perhaps cloes the screen by sending 0x00 to the uart, but may just break the whole code.
                screen_close()
        if time.monotonic() > last_can+10 and not is_shutting_down:
            is_shutting_down = True
            print("Shutting down...")
            dbg_flash(2)
            hid_press_ctrlaltdel()
            await asyncio.sleep(1)
            hid_press(Keycode.DOWN_ARROW)
            await asyncio.sleep(0.5)
            hid_press(Keycode.UP_ARROW)
            await asyncio.sleep(0.5)
            hid_press(Keycode.ENTER)
            for i in range(0,20):
                led.value=True
                dbg_led.value=True
                await asyncio.sleep(0.5)
                led.value=False
                dbg_led.value=False
                await asyncio.sleep(0.5)
            power_relay.value=False
            dbg_led.value=False
            slow_timer=time.monotonic()
            while True:
                msg = listener.receive()
                if msg is not None:
                    last_can = time.monotonic()
                    is_shutting_down = False 
                    break
                # slow blink while sleeping
                if time.monotonic()-slow_timer>10:
                    slow_timer=time.monotonic()
                    dbg_led.value=True
                    await asyncio.sleep(0.1)
                    dbg_led.value=False
                await asyncio.sleep(0.1)
        await asyncio.sleep(0.01)
asyncio.run(asyncio.gather(screen_open(), screen_close(), rev_cam_switching(), media_buttons()))