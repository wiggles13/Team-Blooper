import time
import RPi.GPIO as GPIO
from lazy_susan import stop_event


Trig = 20   
Echo = 21
#ranges at which cup should be detected. still needs fine tuning.
dist_min = 7 #min distance a cup should be detected at (cm)
dist_max = 15 #max distance a cup should be detected at (cm)
dist_stop = 10 #distance at which cup should be stopped (cm)
Max_Echo = .025    #max reliable data point


#GPIO setup
GPIO.setmode(GPIO.BCM)
GPIO.setup(Trig, GPIO.OUT, initial=GPIO.LOW)
GPIO.setup(Echo, GPIO.IN)

#only returns when range finder detects something within the specified range
#returns error if 15 seconds pass before detecting a cup.
def detect_range():
    count = 0
    start = time.perf_counter()
    while count<3:              #waits until the cup is detected three times to prevent error
        time_dist = echo_time()
        if time_dist is not None:
            dist = time_dist*34300/2
            if dist>dist_min and dist<dist_max:
                count+=1
        if (time.perf_counter()-start)>15: #if 15 seconds pass throws an error
            raise Exception("cup not found in 15 seconds")
        time.sleep(.6)

        

#sends pulse and returns time until it returns or none if bad data
def echo_time():
    if GPIO.input(Echo) == 1:
        return None
    GPIO.output(Trig, GPIO.HIGH)
    time.sleep(10e-6)
    GPIO.output(Trig, GPIO.LOW)
    err = time.perf_counter()
    while GPIO.input(Echo) == 0:
        if time.perf_counter()- err>.04:
            return None
    start = time.perf_counter()
    while GPIO.input(Echo) == 1: 
        pass
    end = time.perf_counter()
    width = end-start
    if width <=0 or width>Max_Echo:
        return None #bad data
    return width


#needed so that the lazy suzan stops at a consistent spot. returns true when the cup is back at the right spot
def stop_rotate():
    count = 0
    start = time.perf_counter()
    while count<1:
        time.sleep(1)
        time_dist = echo_time()
        if time_dist is not None:
            dist = time_dist*34300/2
            if dist>dist_min and dist<dist_stop:
                count+=1
            if start-time.perf_counter()>6.5:
                count+=1
    stop_event.set() #tells the stepper to stop