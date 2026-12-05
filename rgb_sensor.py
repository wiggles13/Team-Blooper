import apds9960_color as apds
import time

sensor = apds.APDS9960(gain=apds.GAIN_4X)

#color we want to detect, may get changed later
correct_color = "cyan" 

#uses rgb sensor to detect certain color values
#returns string of the detected color
#gives error if 15 seconds pass without seeing the correct color
def detect_color():
    start = time.perf_counter()
    sensor.calibrate_white()
    while True:
        if correct_color == apds.name_color(sensor.read_rgb()[0]):
            return correct_color
        if (time.perf_counter()-start)>15:
            raise Exception("no valid color detected")
        time.sleep(1)

detect_color()