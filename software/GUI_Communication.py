'''
    This program creates a GUI to communicate with ESP32. 
    Then, we can tune three parameters Kp, Ki, Kd of the PID Controller.
    
    Programmer: Nguyen Hai Nam
'''

import tkinter as tk                    # Create GUI
import Computer_Transmitter as cpt      # Communicate with ESP32 (cpt - computer transmitter)
from tkinter import messagebox

# Constants - Adjustment range for PID parameters
RESOLUTION = 0.01
START_VALUE = 0.0
END_VALUE = 10

# Private IP address and port of ESP32
IP_ESP32 = "172.20.10.2"
PORT_ESP32 = 9090               # Computer sends data to port 9090 of ESP32
TIMEOUT = 1.0

# Command sending cycle when holding control button (ms)
SEND_INTERVAL = 100

IP_COMPUTER = "192.168.1.40"
PORT_COMPUTER = 9099

class GUI:
    # Constructor
    def __init__(self):
        ## Create instance of ComputerTransmitter class
        self.transmitter = cpt.ComputerTransmitter(host=IP_COMPUTER, port=PORT_COMPUTER, timeout=TIMEOUT)
        
        ## Three tuning parameters Kp, Ki, Kd
        self.Kp = 0
        self.Ki = 0
        self.Kd = 0
        
        ## Control mode selection
        self.mode = None  

        ## Header, message of data packet sent down to EPS32
        self.__header = None
        self.__message = None  
        
        ## Variables used for continuous sending purpose when pressing button
        self.holdJob = None             ## Store ID of previous button press
        self.currentDirection = None    ## Control direction pressed

        ## Create window
        self.root = tk.Tk()
        self.root.title("GUI for Tuning PID")
        self.root.geometry("500x600")
        tk.Label(self.root, text="Tuning PID", font=("Arial", 18), justify="center").pack()

        ''' Sliders
            sliderFrame
            Three sliders corresponding to three parameters Kp, Ki, Kd
            +) Value: 0 - 10 with resolution 0.01
            +) When value changes, tkinter automatically calls command function
            Use 'lambda' keyword to create callback function - lambda val, parameter = "Kp": self.tuning_paramter
            -> This helps pass two arguments into tuning_parameter function
        '''
        self.sliderFrame = tk.Frame(self.root)
        
        # Kp
        self.slider_Kp = tk.Scale(self.sliderFrame, from_=START_VALUE, to=END_VALUE, orient=tk.HORIZONTAL, length = 200,
                                  label="Propotional - Kp",
                                  resolution=RESOLUTION, 
                                  command=lambda val, par = "Kp": self.tuning_paramter(par, val))
        self.slider_Kp.set(0.0)        ## Set the default value: 0.0
        self.slider_Kp.pack(padx=10, pady=10)

        # Ki
        self.slider_Ki = tk.Scale(self.sliderFrame, from_=START_VALUE, to=END_VALUE, orient=tk.HORIZONTAL, length = 200, 
                                  label="Integral - Ki",
                                  resolution=RESOLUTION, 
                                  command=lambda val, par = "Ki": self.tuning_paramter(par, val))
        self.slider_Ki.set(0.0)        ## Set the default value: 0.0
        self.slider_Ki.pack(padx=10, pady=10)

        # Kd
        self.slider_Kd = tk.Scale(self.sliderFrame, from_=START_VALUE, to=END_VALUE, orient=tk.HORIZONTAL, length = 200, 
                                  label="Deriative - Kd",
                                  resolution=RESOLUTION, 
                                  command=lambda val, par = "Kd": self.tuning_paramter(par, val))
        self.slider_Kd.set(0.0)        ## Set the default value: 0.0
        self.slider_Kd.pack(padx=10, pady=10)

        self.sliderFrame.pack()

        ''' Button
            buttonFrame
            - Two Send / Clear buttons (Row 0)
            +) Send: Send three tuning parameters
            +) Clear: Reset all parameters to default
            - Two radioButtons to select Auto/Manual mode
            +) Auto: Line car automatically follows line
            +) Manual: Adjust direction through GUI
        '''
        self.buttonFrame = tk.Frame(self.root)
        self.buttonFrame.columnconfigure(0, weight=1)
        self.buttonFrame.columnconfigure(1, weight=1)

        self.mode = tk.IntVar()

        ## Create button to send three tuning parameters
        self.sendButton = tk.Button(self.buttonFrame, text="Send", font=("Arial", 16), command=self.transmit_tuning_parameters)
        ## Reset all parameters button
        self.clearButton = tk.Button(self.buttonFrame, text="Clear", font=('Arial', 16), command=self.reset_parameter)
        ## Mode selection (self.mode = 0 -> Auto , 1 -> Manual)
        self.autoButton = tk.Radiobutton(self.buttonFrame, text="Auto", variable=self.mode, font=("Arial", 12),
                                         value=0,
                                         command=self.choose_mode)
        self.mannualButton = tk.Radiobutton(self.buttonFrame, text="Manual", variable=self.mode, font=("Arial", 12),
                                         value=1,
                                         command=self.choose_mode)

        self.sendButton.grid(row=0, column=0)
        self.clearButton.grid(row=0, column=1)
        self.autoButton.grid(row=1, column=0)
        self.mannualButton.grid(row=1, column=1)
        
        self.buttonFrame.pack(padx=10, pady=10)

        self.root.protocol("WM_DELETE_WINDOW", self.is_closing)

        tk.Label(self.root, text="Control Buttons", font=("Arial", 18), justify="center").pack()

        '''
            Control Frame
            4 buttons corresponding to 4 modes: FORWARD, REVERSED, LEFT, RIGHT
        '''
        self.controlFrame = tk.Frame(self.root)
        self.controlFrame.columnconfigure(0, weight=1)
        self.controlFrame.columnconfigure(1, weight=1)
        self.forwardButton = tk.Button(self.controlFrame, text="FORWARD", font=('Arial', 16))                                    
        self.reversedButton = tk.Button(self.controlFrame, text="REVERSED", font=('Arial', 16))                                  
        self.leftButton = tk.Button(self.controlFrame, text="LEFT", font=('Arial', 16))                      
        self.rightButton = tk.Button(self.controlFrame, text="RIGHT", font=('Arial', 16))
        self.stopButton = tk.Button(self.controlFrame, text="STOP", font=('Arial', 16))
                                       
        self.forwardButton.grid(row=0, column=0, sticky=tk.E + tk.W)
        self.reversedButton.grid(row=0, column=1, sticky=tk.E + tk.W)
        self.leftButton.grid(row=1, column=0, sticky=tk.E + tk.W)
        self.rightButton.grid(row=1, column=1, sticky=tk.E + tk.W)
        self.stopButton.grid(row=2, column=0, sticky=tk.E + tk.W)

        self.controlFrame.pack(fill="x")
        
        # Assign hold / release button events
        self.bind_hold_button(self.forwardButton, "FORWARD")
        self.bind_hold_button(self.reversedButton, "REVERSED")
        self.bind_hold_button(self.leftButton, "LEFT")
        self.bind_hold_button(self.rightButton, "RIGHT")
        self.bind_hold_button(self.stopButton, "STOP")
                                    
        self.root.mainloop()
    
    # Methods
    ##------------------------Mode selection----------------------##
    def choose_mode(self):
        header = "(MODE)"
        message = "MANUAL" if self.mode.get() == 1 else "AUTO"
        self.sending_data(header=header, message=message)

    ##------------------------Tune parameters Kp, Ki, Kd-----------------##
    def tuning_paramter(self, parameter, value):
        if (parameter=="Kp"):
            self.Kp = float(value)
        elif (parameter=="Ki"):
            self.Ki = float(value)
        else:
            self.Kd = float(value)
    
    ##--------------------Send command to control robot direction------------------##
    def controling_direction(self, mode):
        header = "(DIR)"
        self.sending_data(header=header, message=mode)
        
    ##------------------------Button press handler function----------------------##
    ## Start continuous sending when holding button
    def start_hold_button(self, mode):
         # Only allow manual control when in MANUAL
        if self.mode.get() != 1:
            messagebox.showwarning("Warning", "Please choose MANUAL mode first!")
            return

        # If there is a scheduled repeat before, cancel it
        self.stop_hold_button()
        
        # Update control direction
        self.currentDirection = mode

        # Send control direction data down to ESP32
        self.controling_direction(mode)

        # Start continuous sending loop
        self.schedule_hold_send()
    
    ## Schedule to send the next command being held
    def schedule_hold_send(self):
        if self.currentDirection is not None:
            self.controling_direction(self.currentDirection)
            ## When you press button: Assign a specific ID to the current transmission 
            ## and after SEND_INTERVAL time, call schedule_hold_send() function again
            self.holdJob = self.root.after(SEND_INTERVAL, self.schedule_hold_send)   
   

    ## Stop sending when releasing button
    def stop_hold_button(self, event=None):
        self.currentDirection = None
        if self.holdJob is not None:
            self.root.after_cancel(self.holdJob)           ## If you release the button, the next data sending schedule will be canceled -> Data sending stops
            self.holdJob = None

    ## Assign hold/release event to each button
    def bind_hold_button(self, button, mode):
        ## Here, lambda creates an intermediate function to pass mode argument into start_hold_button() function
        button.bind("<ButtonPress-1>", lambda event: self.start_hold_button(mode))    
        button.bind("<ButtonRelease-1>", self.stop_hold_button)

    ##--------------------------Data transmission functions-----------------------------##
    ## Transmit parameters Kp, Ki, Kd 
    def transmit_tuning_parameters(self):
        ## Format: Kp:{:.3f},Ki:{:.3f}, Kd:{:.3f}
        ## Example: message = "Kp:1.000,Ki:0.075,Kd:0.021"
        ## Send three parameters to ESP32
        header = "(PID)"
        message = str("Kp:{:.3f},Ki:{:.3f},Kd:{:.3f}".format(self.Kp, self.Ki, self.Kd))
        isConfirm, announce = self.sending_data(header=header, message=message)

        ## Data transmission failed
        if (isConfirm == 0):
            messagebox.showerror("Falied", announce)
        ## Confirm that ESP32 has received the message
        else:
            messagebox.showinfo("Success", announce)

    ## Message sent to ESP32
    def sending_data(self, header, message):  
        isConfirm, announce = self.transmitter.Computer_Send_Message(header=header, message=message, 
                                                                    IP_Receiver=IP_ESP32,
                                                                    PORT_Receiver=PORT_ESP32,
                                                                    ACK=True if header == "(PID)" else False)
        return isConfirm, announce
        
    ## Reset all parameters to default
    def reset_parameter(self):
        self.slider_Kp.set(0.0)        ## Set default value: 0.0
        self.slider_Ki.set(0.0)        ## Set default value: 0.0
        self.slider_Kd.set(0.0)        ## Set default value: 0.0
    
    ##-------------------------------Confirmation function------------------##
    ## Ask for confirmation when closing GUI.
    def is_closing(self):
        '''
            messagebox.askyesno(): Yes / No
            Returns True if Yes is selected. Otherwise No.
        '''
        if messagebox.askyesno(title="Quit?", message="Do you really want to quit?"):
            self.root.destroy()
    

if __name__ == "__main__":
    GUI()
