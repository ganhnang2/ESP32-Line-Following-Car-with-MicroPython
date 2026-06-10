# Line Follower Robot with Remote Control

A smart line follower robot project using the **ESP32** microcontroller and **MicroPython** programming language. The robot is equipped with a PID controller for smooth movement, and it can be switched to manual remote control mode via a computer GUI using the **UDP** protocol.

---

## Hardware

The project uses the following basic components:

| Component | Quantity | Role |
| :--- | :---: | :--- |
| **ESP32 (MCU)** | 1 | Main microcontroller, processes the PID algorithm and handles network communication. |
| **JGA25 N370 Motor** | 2 | DC gear motor providing stable traction. |
| **TB6612FNG IC** | 1 | High-efficiency motor driver. |
| **Line Sensor** | 8 | Array of 8 IR sensors for accurate line detection. |
| **LCD16x02 Display** | 1 | Displays the IP address, operating mode, and real-time data. |
| **LM2596 Buck Converter**| 1 | Step-down module providing stable power to the system. |
| **18650 Battery & Holder** | 3 | Provides power to the entire system. |
| **Wheel** | 2 | Rubber wheels for anti-slip. |

---

## Project Structure

The project is organized in a standard way, consisting of the following main parts:

```text
Code/
├── docs/
│   └── image/                        # Contains actual images of the project
├── firmware/                         # MicroPython source code running on the ESP32
│   ├── core/                         # Control modules and libraries
│   │   ├── Controller/               # PID Controller (PID_Controller.py)
│   │   ├── LCD16x02/                 # LCD Display Library (LCD16x02.py)
│   │   ├── Motor_Driver/             # Motor Driver Library (Driver_TB6612FNG.py)
│   │   ├── Sensor_array/             # Reading the IR sensor array (Line_sensor.py)
│   │   └── Tuning_PID/               # UDP Server receiving configuration signals (ESP32_Receiver_new.py)
│   └── main.py                       # Main program of the robot
├── software/                         # Control software running on the computer
│   ├── Computer_Transmitter.py       # UDP Client sending commands (Back-end)
│   └── GUI_Communication.py          # Tkinter User Interface (Front-end)
├── .gitignore
└── README.md
```

---

## Software

The project is divided into two parallel operating software systems:

### 1. ESP32 Side (Firmware - Server)
- Programmed in **MicroPython**.
- The `main.py` program initializes the WiFi connection, displays the IP on the LCD screen, and then continuously listens for PID parameters or remote control signals.
- Processes the PID control algorithm to keep the robot smoothly following the lane by analyzing weights from the 8-IR sensor array.

### 2. Computer Side (Software - Client)
- Programmed in **Python**, utilizing the `tkinter` library to create a graphical user interface (GUI).
- Communicates with the ESP32 via the **UDP** protocol. UDP was chosen to provide ultra-fast response times, meeting real-time requirements.
- Provides two control modes:
  - **Manual:** The user clicks the buttons on the GUI to control the robot (Forward, Backward, Left, Right, Stop).
  - **Auto:** Sends the $K_p$, $K_i$, $K_d$ parameters to the robot to fine-tune the PID controller directly while the robot is running, without needing to re-upload the code.

---

## Instructions for Use

### Step 1: Upload Firmware to ESP32 using Thonny IDE
1. Connect the ESP32 to the computer via a USB cable.
2. Open **Thonny IDE**. Go to the `Run` menu -> `Configure interpreter...` -> Select **MicroPython (ESP32)** and the corresponding COM port.
3. Open the file management window by selecting `View` -> `Files`.
4. In the top half (your computer), navigate to the `firmware` folder in the source code.
5. Upload the `main.py` file and all the source code files inside the `firmware/core` folder to the root directory of the ESP32's memory.
6. Click the **Run** button (green Play icon) or press the Reset button on the ESP32 board to start the robot. After a few seconds, the LCD screen will display the robot's IP.

### Step 2: Run the Control GUI on the Computer
1. Ensure both the computer and the ESP32 are connected to **the same WiFi network**.
2. Open the `software` folder using VS Code, Thonny, or the Terminal.
3. Run the GUI file:
   ```bash
   python GUI_Communication.py
   ```
4. On the GUI that appears, you can now configure the PID parameters or press the control buttons to navigate your robot!

---

## Project Images

### Computer Control GUI
![PC GUI](docs/image/GUI(Computer).png)

### Actual Robot Images
![Line Follower Car 1](docs/image/Image_Line_Following_Car_1.jpg)

![Line Follower Car 2](docs/image/Image_Line_Following_Car_2.jpg)

### LCD Display
![Booting up](docs/image/LCD_screen_boot-up.jpg)

![Tracking line](docs/image/LCD_display_line_tracking.jpg)
