from kivy.app import App
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.floatlayout import FloatLayout
from kivy.config import Config
from kivy.core.text import LabelBase
import time as t
from kivy.uix.popup import Popup
from main import func as Func
# from larpmain import func as Func
import threading
from kivy.clock import Clock
# import LARP_strip
import LED_strip
import os, sys, subprocess

LabelBase.register(
    name="Luna2",
    fn_regular="fonts/LunaLuna-lRz5.ttf"
)

Config.set('graphics', 'show_cursor', '0')
Config.set('graphics', 'width', '720')
Config.set('graphics', 'height', '1280')
Config.set('graphics', 'borderless', '1')
Config.set('graphics', 'resizable', '1')

class Menu(App):
    def IceCallback(self, instance, state):
        if state == 'down':
            self.iceval = instance.text
        else:
            self.iceval = "No Selection"
        self.icelabel.text = f"Value: {self.iceval}"
    
    def SizeCallback(self, instance, state):
        if state == 'down':
            self.flavval = instance.text.replace('\n', ' ')
        else:
            self.flavval = "No Selection"
        self.sizelabel.text = f"Value: {self.flavval}"
        
    def BobaCallback(self, instance, state):
        if state == 'down':
            self.bobaval = instance.text
        else:
            self.bobaval = "No Selection"
        self.bobalabel.text = f"Value: {self.bobaval}"
        
    def cr(self):
        readResp = Func.payment()
        print("fin", flush=True)
        Clock.schedule_once(lambda dt: self.bobaMake2(readResp))
    
    def cr_thread(self):
        paythrd = threading.Thread(target=self.cr, daemon=True)
        paythrd.start()
          
    def main(self, ice, boba, flavor):
        mainResp = Func.main(ice, boba, flavor)
        print("fin", flush=True)
        Clock.schedule_once(lambda dt: self.bobaMake3(mainResp))
    
    def main_thread(self, ice, boba, flavor):
        mainthrd = threading.Thread(target=self.main, daemon=True, args=[ice, boba, flavor])
        mainthrd.start()
        
        
    def bobaMake(self, instance, state):
        self.stopper.set()
        self.stopper.clear()
        if state == 'down':
            if (self.iceval != "No Selection") * (self.bobaval != "No Selection") * (self.flavval != "No Selection") != 0:
                exitButsm = Button(text="Please Insert Card", 
                                   font_name="Luna2",
                                   font_size="40sp") 
                popUp = Popup(title='Status', pos_hint={'center_x': 0.5, 'center_y': 0.5}, size_hint= (None, None), size=(500, 200), content=exitButsm)
                exitButsm.bind(on_release=popUp.dismiss)
                Clock.schedule_once(popUp.dismiss, 3)
                popUp.open()
                
                self.cr_thread()
            else:
                choices = ["Ice Level", "Boba Type", "Size"]
                message = [choices[i] for i in [i for i, x in enumerate([self.iceval, self.bobaval, self.flavval]) if x == "No Selection"]]
                
                exitButsm = Button(text=f"{str(message)[1:-1]} are not selected.",
                               font_name="Luna2",
                               font_size="20sp") 
                popUp = Popup(title='Status', pos_hint={'center_x': 0.5, 'center_y': 0.5}, size_hint= (None, None), size=(500, 200), content=exitButsm)
                exitButsm.bind(on_release=popUp.dismiss)
                
                popUp.open()
    def bobaMake2(self, cardRead):
        if cardRead == 1:
            exitButNP = Button(text="No Payment Recieved.", 
                            font_name="Luna2",
                            font_size="40sp") 
            popUpNP = Popup(title='Status', pos_hint={'center_x': 0.5, 'center_y': 0.5}, size_hint= (None, None), size=(500, 200), content=exitButNP)
            exitButNP.bind(on_release=popUpNP.dismiss)
            popUpNP.open()
        
        else:
            exitButMake = Button(text="Payment Recieved! Making Boba...", 
                            font_name="Luna2",
                            font_size="40sp") 
            popUpMake = Popup(title='Status', pos_hint={'center_x': 0.5, 'center_y': 0.5}, size_hint= (None, None), size=(800, 200), content=exitButMake)
            exitButMake.bind(on_release=popUpMake.dismiss)
            Clock.schedule_once(popUpMake.dismiss, 5)
            popUpMake.open()
            
            self.loadingim = Image(
                            source='icons/textanim.gif',
                            allow_stretch=False,
                            keep_ratio=True,
                            anim_delay= 1 / 10,
                            pos_hint={'center_x': 0.5, 'center_y': 0.13},
                            size_hint= (None, None), size=(533, 75))
            
            self.loadingim1 = Image(
                            source='icons/textanim1.gif',
                            allow_stretch=False,
                            keep_ratio=True,
                            anim_delay= 1 / 10,
                            pos_hint={'center_x': 0.5, 'center_y': 0.13},
                            size_hint= (None, None), size=(533, 75))
            
            self.loadingim2 = Image(
                            source='icons/textanim2.gif',
                            allow_stretch=False,
                            keep_ratio=True,
                            anim_delay= 1 / 10,
                            pos_hint={'center_x': 0.5, 'center_y': 0.13},
                            size_hint= (None, None), size=(533, 75))
            
            self.backgrounder.add_widget(self.loadingim)
                        
            Clock.schedule_once(lambda dt: self.backgrounder.remove_widget(self.loadingim), 3)
            Clock.schedule_once(lambda dt: self.backgrounder.add_widget(self.loadingim1), 3)
            
            Clock.schedule_once(lambda dt: self.backgrounder.remove_widget(self.loadingim1), 6)
            Clock.schedule_once(lambda dt: self.backgrounder.add_widget(self.loadingim2), 6)
            
            self.main_thread(self.iceval, self.bobaval, self.flavval)

            timetot = self.timers[self.flavval] + self.timers[self.bobaval] + self.timers[self.iceval]
            game = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bouncy_blooper.py")
            print(game)
            subprocess.run([sys.executable, game, "--duration", str(timetot)])
        
    def bobaMake3(self, response):
        if response == 0:
            exitBut2 = Button(text=f"Success!", 
                            font_name="Luna2",
                            font_size="40sp") 
            popUp2 = Popup(title='Status', pos_hint={'center_x': 0.5, 'center_y': 0.5}, size_hint= (None, None), size=(500, 200), content=exitBut2)
            exitBut2.bind(on_release=popUp2.dismiss)
            popUp2.open()
            
            self.loadingim3 = Image(
                            source='icons/textanim3.gif',
                            allow_stretch=False,
                            keep_ratio=True,
                            anim_delay= 1 / 10,
                            pos_hint={'center_x': 0.5, 'center_y': 0.13},
                            size_hint= (None, None), size=(533, 75))
            self.backgrounder.remove_widget(self.loadingim2)
            self.backgrounder.add_widget(self.loadingim3)
            
            Clock.schedule_once(lambda dt: self.backgrounder.remove_widget(self.loadingim3), 4)
            self.idlethrd = threading.Thread(target=LED_strip.idle, daemon=True, args=[])
            self.idlethrd.start()
            
        else:
            self.backgrounder.remove_widget(self.loadingim2)
            exitButFail = Button(text=f"No Cup Found!", 
                            font_name="Luna2",
                            font_size="40sp") 
            popUpFail = Popup(title='Status', pos_hint={'center_x': 0.5, 'center_y': 0.5}, size_hint= (None, None), size=(500, 200), content=exitButFail)
            exitButFail.bind(on_release=popUpFail.dismiss)
            popUpFail.open()

    def closing(self, instance):
        LED_strip.clear_idle(self.idlethrd)
        App.get_running_app().stop()

    def build(self):
        self.timers = {
            "The Milky Way": 65,
            "The Dust Storm": 75,
            "Accretion Mix": 120,
            "Lunartic Delight": 65,
            "No Boba": 0,
            "Few Boba": 0.25,
            "Medium Boba": 0.4,
            "Many Boba": 0.5,
            "No Ice": 0,
            "Low Ice": 6,
            "Normal Ice": 10,
            "Many Ice":14
        }
        
        self.stopper = threading.Event()
        idlethrd = threading.Thread(target=LED_strip.idle, daemon=True, args=[])
        idlethrd.start()
        
        self.backgrounder = FloatLayout()

        # Background image
        background = Image(
            source='icons/moony.gif',
            allow_stretch=False,
            keep_ratio=True,
            anim_delay= 1 / 3)
        
        self.backgrounder.add_widget(background)
        
        self.iceval = "No Selection"
        self.icelabel = Label(text=f"Value: {self.iceval}", 
                              pos_hint={'center_x': 0.5, 'center_y': 0.8},
                              font_name="Luna2",
                              font_size="30sp")
        
        self.flavval = "No Selection"
        self.sizelabel = Label(text=f"Value: {self.flavval}", 
                               pos_hint={'center_x': 0.5, 'center_y': 0.62},
                               font_name="Luna2",
                               font_size="30sp")
        self.bobaval = "No Selection"
        self.bobalabel = Label(text=f"Value: {self.bobaval}", 
                               pos_hint={'center_x': 0.5, 'center_y': 0.44},
                               font_name="Luna2",
                               font_size="30sp")

        Icebtnlow = ToggleButton(text="Low Ice", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/lowIce.png',
                        group = 'ice',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="26sp",
                        pos_hint={'center_x': (275/720), 'center_y': 0.72})
        Icebtnlow.bind(state=self.IceCallback)
        
        Icebtnmed = ToggleButton(text="Normal Ice", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/medIce.png',
                        group = 'ice',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="20sp",
                        pos_hint={'center_x': (445/720), 'center_y': 0.72})
        Icebtnmed.bind(state=self.IceCallback)
        
        Icebtnhigh = ToggleButton(text="Many Ice", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/highIce.png',
                        group = 'ice',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="23sp",
                        pos_hint={'center_x': (615/720), 'center_y': 0.72})
        Icebtnhigh.bind(state=self.IceCallback)
        
        Icebtnno = ToggleButton(text="No Ice", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/noIce.png',
                        group = 'ice',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="27sp",
                        pos_hint={'center_x': (105/720), 'center_y': 0.72})
        Icebtnno.bind(state=self.IceCallback)
        
        milkbtn = ToggleButton(text="The Milky\nWay", 
                               halign="center",
                               color=(1, 1, 1, 0.8),
                               background_normal='icons/milkNo.png',
                               background_down='icons/milkYes.png',
                               group = 'size',
                               size_hint=(None, None),
                               size=(160, 160),
                               font_name="Luna2",
                               font_size="27sp",
                               pos_hint={'center_x': (105/720), 'center_y': 0.54})
        milkbtn.bind(state=self.SizeCallback)
        
        dustbtn = ToggleButton(text="The Dust\nStorm", 
                               halign="center",
                               color=(1, 1, 1, 0.8),
                               background_normal='icons/dustNo.png',
                               background_down='icons/dustYes.png',
                               group = 'size',
                               size_hint=(None, None),
                               size=(160, 160),
                               font_name="Luna2",
                               font_size="25sp",
                               pos_hint={'center_x': (275/720), 'center_y': 0.54})
        dustbtn.bind(state=self.SizeCallback)
        
        accbtn = ToggleButton(text="Accretion\nMix",
                              halign="center", 
                              color=(1, 1, 1, 0.8),
                              background_normal='icons/accNo.png',
                              background_down='icons/accYes.png',
                              group = 'size',
                              size_hint=(None, None),
                              size=(160, 160),
                              font_name="Luna2",
                              font_size="30sp",
                              pos_hint={'center_x': (445/720), 'center_y': 0.54})
        accbtn.bind(state=self.SizeCallback)
        
        lunbtn = ToggleButton(text="Lunartic\nDelight",
                              halign="center",
                              color=(1, 1, 1, 0.8),
                              background_normal='icons/lunaNo.png',
                              background_down='icons/lunaYes.png',
                              group = 'size',
                              size_hint=(None, None),
                              size=(160, 160),
                              font_name="Luna2",
                              font_size="30sp",
                              pos_hint={'center_x': (615/720), 'center_y': 0.54})
        lunbtn.bind(state=self.SizeCallback)
        
        bobabtnfew = ToggleButton(text="Few Boba", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/bobaLow.png',
                        group = 'boba',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="20sp",
                        pos_hint={'center_x': (275/720), 'center_y': 0.36})
        bobabtnfew.bind(state=self.BobaCallback)
        
        bobabtnno = ToggleButton(text="No Boba", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/noBoba.png',
                        group = 'boba',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="23sp",
                        pos_hint={'center_x': (105/720), 'center_y': 0.36})
        bobabtnno.bind(state=self.BobaCallback)
        
        bobabtnmed = ToggleButton(text="Medium Boba", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/bobaMed.png',
                        group = 'boba',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="17sp",
                        pos_hint={'center_x': (445/720), 'center_y': 0.36})
        bobabtnmed.bind(state=self.BobaCallback)
        
        bobabtnmany = ToggleButton(text="Many Boba", 
                        background_normal='icons/noSelect.png',
                        background_down='icons/bobaHigh.png',
                        group = 'boba',
                        size_hint=(None, None),
                        size=(160, 160),
                        font_name="Luna2",
                        font_size="20sp",
                        pos_hint={'center_x': (615/720), 'center_y': 0.36})
        bobabtnmany.bind(state=self.BobaCallback)
        
        for but in [Icebtnno, Icebtnlow, Icebtnmed, Icebtnhigh]:
            self.backgrounder.add_widget(but)
        
        for but in [milkbtn, dustbtn, accbtn, lunbtn]:
            self.backgrounder.add_widget(but)
            
        for but in [bobabtnno, bobabtnfew, bobabtnmed, bobabtnmany]:
            self.backgrounder.add_widget(but)
        
        submitBut = Button(text="Make Boba!", size_hint=(None, None),
                           size=(256, 64), pos_hint={'center_x': 0.5, 'center_y': 0.26},
                           font_name="Luna2", font_size="20sp") 
        submitBut.bind(state=self.bobaMake)
        
        exitBut = Button(text="x", size_hint=(None, None),
                                        size=(24, 24), pos_hint={'center_x': 0.92, 'center_y': 0.97}) 
        exitBut.bind(on_release=self.closing)
        
        lockBut = Button(text="Selection Lock", size_hint=(None, None),
                         size=(160, 160), pos_hint={'center_x': 615/720, 'center_y': 0.225})
        
        self.backgrounder.add_widget(self.icelabel)
        self.backgrounder.add_widget(self.sizelabel)
        self.backgrounder.add_widget(self.bobalabel)
        self.backgrounder.add_widget(submitBut)
        self.backgrounder.add_widget(exitBut)
        self.backgrounder.add_widget(lockBut)

        return self.backgrounder

if __name__ == "__main__":
    try:
        Menu().run()
    except KeyboardInterrupt:
        pass
    finally:
        pass
    