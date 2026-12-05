#different files for all of the parts
import LED_strip
from time import sleep
import threading


LED_thread2 = threading.Thread(target=LED_strip.idle) #make the LED quickly flash
LED_thread2.start()

#detects if payment happened. returns 1 on failure, returns 0 on success
def payment(input):
    LED_strip.pause_idle.clear()
    print("stop")
    sleep(2)
    LED_strip.change_color("yellow")
    sleep(2)
    #try to detect a color
    if input:
        LED_strip.change_color("red")
        sleep(1)
        LED_strip.pause_idle.set()
        return 1 #a invalid color was detected
    LED_strip.change_color("green")
    sleep(1)
    return 0

#runs the entire project. returns 2 if cup not detected. returns 0 on success
#takes amount of ice, boba, and the flavor as arguments
def main(input):
    LED_strip.stop_quick.clear()
    LED_thread = threading.Thread(target=LED_strip.quick_rainbow) #make the LED quickly flash
    LED_thread.start()

    #try to detect presence of cup
    if input:
        LED_strip.stop_quick.set()
        LED_thread.join()
        LED_strip.pause_idle.set()
        return 2 # a cup wasn't detected in 20 seconds

    LED_strip.change_brightness(.25)

    #rotates then dispenses boba
    print("boba")
    sleep(5)

    LED_strip.change_brightness(.5)

    #rotates then dispenses tea
    print("tea")
    sleep(5)

    LED_strip.change_brightness(.75)

    #rotates then dispenses ice
    print("ice")
    sleep(5)

    LED_strip.change_brightness(1)

    sleep(2)

    #flashing stops
    LED_strip.stop_quick.set()
    LED_thread.join()

    LED_strip.change_color("green")
    sleep(1)
    LED_strip.change_brightness(.1)
    LED_strip.pause_idle.set()
    return 0 # working as normal

#sleep(2)
#payment(False)
#sleep(2)
#main(True)
#sleep(2)
payment(False)
sleep(2)
main(False)
LED_strip.clear_idle(LED_thread2)