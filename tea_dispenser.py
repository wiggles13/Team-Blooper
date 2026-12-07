import RPi.GPIO as GPIO
from time import sleep
import sys, os, subprocess

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(13, GPIO.OUT)
GPIO.setup(19, GPIO.OUT)
GPIO.setup(26, GPIO.OUT)

#dispenses tea takes string flavor as argument
def dispense(pump):
    if pump == "The Dust Storm" or pump == "Lunartic Delight":
        pin = 13
        time_dispense = 60
    if pump == "The Milky Way":
        pin = 19
        time_dispense = 70
    if pump == "Accretion Mix":
        pin = 26
        time_dispense = 120
    GPIO.output(pin, GPIO.HIGH)
    game = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bouncy_blooper.py")
    subprocess.run([sys.executable, game, "--duration", str(time_dispense)])
    GPIO.output(pin, GPIO.LOW)