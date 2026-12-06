#different files for all of the parts
import range_finder
import lazy_susan
from time import sleep
import threading


lazy_susan.rotate()
sleep(1)
lazy_susan.rotate(adjust=.9)
sleep(1)
lazy_susan.rotate(adjust=.5)
sleep(1)
#rotates back to start
motor_thread = threading.Thread(target=lazy_susan.reset_pos)
sensor_thread = threading.Thread(target=range_finder.stop_rotate)

motor_thread.start()
sensor_thread.start()

motor_thread.join()

print("done")

