import board
import neopixel
import time
import multiprocessing as mp
import threading

pixels = neopixel.NeoPixel(board.D18, 30, brightness=.1)
pause_idle = threading.Event() #tells idle to pause
pause_idle.set()
stop_idle = threading.Event() #
stop_quick = threading.Event() #

#pixels[led_number] = (0-255 R, 0-255 G, 0-255 B)  
#pixels.show() - makes the change happen
#pixls.fill(c, first, count) c-32 bit color value, first- first pixel, count-number of pixiles if only c will fill entire strip

#takes a string as an argument
#changes the color depending on the inputed string
def change_color(color):
    if color == "red":
        pixels.fill((255,0,0))
        pixels.show()
    elif color == "blue":
        pixels.fill((0,0,255))
        pixels.show()
    elif color == "green":
        pixels.fill((0,255,0))
        pixels.show()
    elif color == "yellow":
        pixels.fill((255,165,0))
        pixels.show()
    elif color == "orange":
        pixels.fill((245, 80, 0))
        pixels.show()
    elif color == "purple":
        pixels.fill((128, 0 ,128))
        pixels.show()
    elif color == "white":
        pixels.fill((255, 255, 255))
        pixels.show()

# swiftly changes the color through the entire rainbow
def rainbow():
    change_color("red")
    time.sleep(.3)
    change_color("orange")
    time.sleep(.3)
    change_color("yellow")
    time.sleep(.3)
    change_color("green")
    time.sleep(.3)
    change_color("blue")
    time.sleep(.3)
    change_color("purple")


#breaths through the entire circuit
def idle():
    while not stop_idle.is_set(): 
        while pause_idle.is_set():
            for i in range(255):
                if not pause_idle.is_set():
                    break
                pixels.fill((255-i, i, 0))
                time.sleep(.01)
            for i in range(255):
                if not pause_idle.is_set():
                    break
                pixels.fill((0, 255-i, i))
                time.sleep(.01)
            for i in range(255):
                if not pause_idle.is_set():
                    break
                pixels.fill((i, 0, 255-i))
                time.sleep(.01)
        if stop_idle.is_set():
            break
        pause_idle.wait()

#breaths through the entire circuit
#if multithreading makes this too slow, try intervals of 2,3 etc with 2x, 3x, etc sleep time
def quick_rainbow():
    while not stop_quick.is_set():
        for i in range(255):
            pixels.fill((255-i, i, 0))
            time.sleep(.001)
        for i in range(255):
            pixels.fill((0, 255-i, i))
            time.sleep(.001)
        for i in range(255):
            pixels.fill((i, 0, 255-i))
            time.sleep(.001)

#changes brightness takes float from 0-1, 1 is bright, 0 is off
def change_brightness(brightness):
    pixels.brightness = brightness



#clears the LED strip
def clear():
    pixels.fill((0, 0 ,0))
    pixels.show()

def clear_idle(thread):
    pause_idle.clear()
    stop_idle.set()
    thread.join()
    clear()