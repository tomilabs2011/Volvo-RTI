import digitalio
import board
import usb_hid
import time
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keycode import Keycode


dbg_led = digitalio.DigitalInOut(board.GP14)
dbg_led.direction = digitalio.Direction.OUTPUT

usb_connected = digitalio.DigitalInOut(board.GP15)
usb_connected.direction = digitalio.Direction.INPUT


#hid setup
kbd=None

def dbg_flash(times):
    for _ in range(times):
        dbg_led.value=True
        time.sleep(0.2)
        dbg_led.value=False
        time.sleep(0.2)
    time.sleep(1)

def hid_start():
    global kbd
    kbd=None
    if usb_connected.value==True:
        try:
            print("### start HID")
            kbd = Keyboard(usb_hid.devices)
            print("### HID started")
        except:
            dbg_flash(6)

def hid_press(key):
    print("### press",key)
    if usb_connected.value==True:
        if kbd==None:
            hid_start()
        try:
            kbd.send(key)
        except:
            pass

def hid_press_ctrlaltdel():
    if usb_connected.value==True:
        print("### press ctrlaltdel")
        if kbd==None:
            hid_start()
        try:
            kbd.send(Keycode.CONTROL,Keycode.ALT,Keycode.DELETE)
        except:
            print("### press ctrlaltdel failed")
            pass
