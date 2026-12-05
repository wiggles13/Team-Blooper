import time

def change_color(color):
    if color == "red":
        pass
    elif color == "blue":
        pass
    elif color == "green":
        pass
    elif color == "yellow":
        pass
    elif color == "orange":
        pass
    elif color == "purple":
        pass
    elif color == "white":
        pass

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
def idle(self):
    while not self.stopper.is_set():
        for i in range(255):
            time.sleep(.01)
        for i in range(255):
            time.sleep(.01)
        for i in range(255):
            time.sleep(.01)



#clears the LED strip
def clear():
    pass