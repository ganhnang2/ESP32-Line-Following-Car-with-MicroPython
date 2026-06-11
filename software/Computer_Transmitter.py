'''
    The computer has transmitted three parameters Kp, Ki, and Kd to tune the PID Controller via UDP
    → This script is run on the computer
    The message format will be structured as follows:  
    {Header}{Data}
    +) Header:
    (PID): Send three tuning parameters Kp, Ki, Kd
    (DIR): Send navigation commands for line follower robot
    (MODE): Select operating mode for line follower car
    +) Data:
    For PID command: [Kp, Ki, Kd]
    For DIR command: FORWARD/REVERSED/LEFT/RIGHT
    For MODE command: AUTO/MANUAL
'''

import socket
import time

class ComputerTransmitter:
    #--------------------Constructor-------------------#
    def __init__(self, host="0.0.0.0", port=9090, timeout=1.0):
        # Private IP address and port
        self.__HOST = host                 
        self.__PORT = port                 
        self.__timeout = timeout                 

        # UDP Socket
        self.client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    #--------------------Method-------------------#
    ''' This function is responsible for sending data down to ESP32
    Receives arguments including:
        - Header: Title 
        - message: Content of the message sent
        - IP_Receiver, PORT_Receiver: IP address and PORT of the receiver (ESP32)
        - ACK: Allowed to receive feedback signal from ESP32 or not
    '''
    def Computer_Send_Message(self, header="(PID)", message="Kp:0.000,Ki:0.000,Kd:0.000", 
                                IP_Receiver="0.0.0.0",
                                PORT_Receiver=9090, 
                                ACK=False):
        ## Set timeout to avoid freezing the program when ESP32 does not send feedback
        ## NOTE: Set timeout here to avoid continuous timeout error
        self.client.settimeout(self.__timeout)

        ## Message format
        string = f"{header}{message}"
        self.client.sendto(string.encode('utf-8'), (IP_Receiver, PORT_Receiver))
        print(f"(From computer) Sent packet \"{string}\" to {IP_Receiver}:{PORT_Receiver}")      ## (Debug)
        
        if (ACK == True):
            isConfirm, announce = self.Computer_Receive_Data()
            return isConfirm, announce    
        else:
            return 1, "No ACK requested" 
    
    def Computer_Receive_Data(self):
        isConfirm = 0           # Confirm whether the transmission session is successful or not?
        announce = ""           # Store feedback received from ESP32
        
        try:
            data, address = self.client.recvfrom(1024)
            announce = "(From ESP32)" + " " + str(data.decode('utf-8'))
            isConfirm = 1
            # print(f"{announce}")      ## (Debug)
        except socket.timeout:
            ## After 1s from waiting for data, the program will throw a timeout exception
            announce = "Error: Failed to receive response from ESP32!"
            # print(f"{announce}")      ## (Debug)
        return isConfirm, announce  



