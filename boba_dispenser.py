import time
import RPi.GPIO as GPIO

servo_pin = 17

GPIO.setmode(GPIO.BCM)
GPIO.setup(servo_pin, GPIO.OUT)

servo = GPIO.PWM(servo_pin, 50) # 50 Hz signal


start_duty_cycle = 5.5 #ref angle = 0
duty_cycle = 9


#dispenses boba - will take string as argument for amount of boba
def dispense(amount):
    servo.start(start_duty_cycle) # make sure its at the correct start position
    time.sleep(.2)
    servo.stop()
    if amount == "Few Boba":  #time to dispense needs to be determined experimentally
        sleep_time = .25
    elif amount == "Medium Boba":
        sleep_time = .4
    elif amount == "Many Boba":
        sleep_time = .5
    elif amount == "No Boba":
        return
    servo.start(duty_cycle)  #dispense for time determined by amount
    time.sleep(sleep_time)
    servo.stop()
    servo.start(start_duty_cycle) #move back to end
    time.sleep(.5)
    servo.stop()
