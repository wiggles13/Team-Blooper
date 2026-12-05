from time import sleep as slp
from kivy.clock import Clock

class func:
    def payment():
        slp(1)
        try: 
            print("hold...", flush=True)
            slp(2)
        except KeyboardInterrupt:
            return 1
        finally:
            return 0

    def main(ice, boba, flavor):
        slp(1)
        try: 
            print("hold...", flush=True)
            slp(2)
        except KeyboardInterrupt:
            return 2 # a cup wasn't detected in 20 seconds

        print("stp1...", flush=True)
        slp(3)
        

        #rotates then dispenses boba
        print("stp2...", flush=True)
        slp(3)
        
        return 0 # working as normal