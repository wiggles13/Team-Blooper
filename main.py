#different files for all of the parts
import rgb_sensor
import range_finder
import LED_strip
import lazy_susan
import boba_dispenser
import tea_dispenser
import ice_dispenser
from time import sleep
import threading


#detects if payment happened. returns 1 on failure, returns 0 on success
class func:
    def payment():
        LED_strip.pause_idle.clear()
        LED_strip.change_color("yellow")
        #try to detect a color
        try: 
            color = rgb_sensor.detect_color()
        except:
            LED_strip.change_color("red")
            sleep(1)
            LED_strip.pause_idle.set()
            return 1 #a invalid color was detected
        LED_strip.change_color("green")
        sleep(1)
        return 0

    #runs the entire project. returns 2 if cup not detected. returns 0 on success
    #takes amount of ice, boba, and the flavor as arguments
    def main(ice, boba, flavor):
        print("yay")
        range_finder.echo_time()
        LED_strip.stop_quick.clear()
        LED_thread = threading.Thread(target=LED_strip.quick_rainbow) #make the LED quickly flash
        LED_thread.start()

        #try to detect presence of cup
        try: 
            range_finder.detect_range()
        except:
            LED_strip.stop_quick.set()
            LED_thread.join()
            LED_strip.pause_idle.set()
            return 2 # a cup wasn't detected in 20 seconds

        LED_strip.change_brightness(.25)

        #rotates then dispenses boba
        lazy_susan.rotate()
        boba_dispenser.dispense(boba)

        LED_strip.change_brightness(.1)

        #rotates then dispenses tea
        lazy_susan.rotate(adjust=.9)
        tea_dispenser.dispense(flavor)

        LED_strip.change_brightness(.25)

        #rotates then dispenses ice
        lazy_susan.rotate(adjust=.5)
        ice_dispenser.dispense(ice)

        LED_strip.change_brightness(0.25)

        #rotates back to start
        motor_thread = threading.Thread(target=lazy_susan.reset_pos)
        sensor_thread = threading.Thread(target=range_finder.stop_rotate)

        motor_thread.start()
        sensor_thread.start()

        motor_thread.join()

        #flashing stops
        LED_strip.stop_quick.set()
        LED_thread.join()

        LED_strip.change_color("green")
        sleep(1)
        #return to idle
        LED_strip.change_brightness(.1)
        LED_strip.pause_idle.set()
        return 0 # working as normal