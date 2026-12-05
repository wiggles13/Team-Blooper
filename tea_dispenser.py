import RPi.GPIO as GPIO
from time import sleep

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(13, GPIO.OUT)
GPIO.setup(19, GPIO.OUT)
GPIO.setup(26, GPIO.OUT)

#time for the pump to run, needs to be check experimentally
time_dispense = 5

#dispenses tea takes string flavor as argument
def dispense(pump):
    if pump == 1:
        pin = 13
    if pump == 2:
        pin = 19
    if pump == 3:
        pin = 26
    GPIO.output(pin, GPIO.HIGH)
    sleep(time_dispense)
    GPIO.output(pin, GPIO.LOW)