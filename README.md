# Custos Lunos ☾

## What is Custos Lunos?

*Custos Lunos* is a futuristic, post-apocalyptic boba shop that automatically delivers tea from among four delicious custom flavors to a satisfied customer. It offers customization of the amount of ice and boba in each drink.

## Features

- **Four Custom Flavors:** The user can select from four different tea flavors.
- **Adjustable Boba:** The user can customize the amount of boba in their drink.
- **Adjustable Ice:** The user can select their preferred amount of ice.
- **Touchscreen Ordering:** The user can place, customize, and monitor orders through an interactive touchscreen interface.
- **Voucher-Based Payment:** The user can complete transactions with a green voucher ticket.
- **Automated Preparation and Delivery:** The shop coordinates all components to fully prepare and deliver the selected drink without any assistance from human workers.

## Setup and Installation

1. Connect a 5V/3A USB-C power source to the USB-C Power Port to power the Raspberry Pi.
2. Download or clone this GitHub repository onto the Raspberry Pi.
3. Install the required packages if they are not already present (Kivy, threading, Pygame, and `neopixel_write`).
4. Run the main program:

   ```bash
   python3 smovev.py
   ```

## How to Order a Drink

Follow these steps to place an order:

1. **Place an Order:** Use the touchscreen to choose your desired amount of boba, tea flavor, and amount of ice.
2. **Complete Payment:** Insert a valid green boba tea voucher into the payment reader.
3. **Verify Payment:** Wait for the shop to verify the payment.
4. **Place Your Cup:** When the lights turn green, take a cup and place it in the black circle on the tray.
5. **Wait for Order Completion:** Once the tray starts rotating, watch the order progress. When the tea is dispensing, try to beat your high score on *Bouncy Blooper*!
6. **Enjoy Your Drink:** Once the tray has stopped rotating and the screen indicates that the order is complete, remove your cup and enjoy! Straws and lids can be found on the right side of the shop.

## Hardware Components

- 2 × NEMA 17 Stepper Motors
- 1 × TowerPro SG-5010 Servo Motor
- 1 × APDS9960 Color Sensor
- 1 × Raspberry Pi Touch Display 2
- 1 × HC-SR04 Ultrasonic Rangefinder
- 1 × 6V Peristaltic Pump
- 2 × 12V Peristaltic Pumps
- 1 × 9V Battery Pack
- 1 × 9V-to-5V DC Buck Converter
- 4 × 2-AA Battery Packs (3V)
- 1 × 8-AA Battery Pack (12V)
- 1 × Meter-Long NeoPixel LED Strip
- 2 × DRV8833 Stepper Drivers
- Miscellaneous Wires and Jumpers
- Resistors, Diodes, and MOSFETs

## Project Team

Developed as a collaborative project by engineering and physics students at William & Mary under the name *Team Blooper*.

- **Alexis:** Team Leader and PR Assistant
- **Scott:** BOM & Materials Lead and CAD Lead
- **James:** Test & Documentation Lead and Circuit Construction Lead
- **Andrew:** PR Manager and Creative Lead
