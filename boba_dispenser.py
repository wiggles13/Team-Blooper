import time
import RPi.GPIO as GPIO

servo_pin = 17

GPIO.setmode(GPIO.BCM)
GPIO.setup(servo_pin, GPIO.OUT)

servo = GPIO.PWM(servo_pin, 50) # 50 Hz signal

#value to change. must be determined experiementially------------
angle = 1 # angle in degrees that the servo needs to turn


start_duty_cycle = 12.125 #ref angle = 0
duty_cycle = 0.05261168101530792 * angle + 7.390025114627762


#dispenses boba - will take string as argument for amount of boba
def dispense(amount):
    servo.start(start_duty_cycle) # make sure its at the correct start position
    time.sleep(.2)
    servo.stop()
    if amount == "str1":  #time to dispense needs to be determined experimentally
        sleep_time = 1
    elif amount == "str2":
        sleep_time = 2
    elif amount == "str3":
        sleep_time = 3
    servo.start(duty_cycle)  #dispense for time determined by amount
    time.sleep(sleep_time)
    servo.stop()
    servo.start(start_duty_cycle) #move back to end
    time.sleep(1)
    servo.stop()


#test code
try:
    servo.start(start_duty_cycle)
    time.sleep(1)
    servo.stop()

    user_input = input("Enter angle of rotation (degrees): ")
    angle = float(user_input)

    duty_cycle = 0.05261168101530792 * angle + 7.390025114627762
    
    servo.start(duty_cycle)
    time.sleep(1)
    servo.stop()
    print("Servo moved to ", angle, "degrees")

finally:
    servo.stop()
    GPIO.cleanup()
    print("Servo PWM stopped.")