'''
    ESP32 receives data from computer via UDP
    +) IP address in this module is a private IP address
    +) This module is uploaded to ESP32
    
    The message format that ESP32 receives from computer has the following structure:  
    {Header}{Data}
    +) Header:
    (PID): Send three tuning parameters Kp, Ki, Kd
    (DIR): Send navigation commands for line follower robot
    (MODE): Select operating mode for line follower car
    +) Data:
    For PID command: [Kp, Ki, Kd]
    For DIR command: FORWARD/REVERSED/LEFT/RIGHT
    For MODE command: AUTO/MANUAL
    
    Example: Sending DIR command with FORWARD direction, the message structure will be:
    message = "(DIR)FORWARD"
'''
import socket
import network
import time

# Local network IP address and port of ESP32
IP_ESP32 = "192.168.2.152"
PORT_ESP32 = 9090               # Computer sends data to PORT 9090 of ESP32
TIMEOUT = 1.0

# Local network IP address and port of Computer
IP_COMPUTER = "192.168.2.142"
PORT_COMPUTER = 9099            # Computer transmits message to ESP32 on PORT 9099 of computer

class ESP32Receiver:
    # Constructor
    def __init__(self, host="0.0.0.0", port=9090):
        # Configure Socket and UDP
        self.__HOST = host  ## IP 0.0.0.0: Listen to all IP addresses from different local networks
        self.__PORT = port

        # This flag ensures data avoids being sent repeatedly
        self.__isDirectionNew = False
        self.__isPIDNew = False
        self.__isModeNew = False

        # isConfirm: Confirm if the transmission session is successful or failed
        self.__isConfirm = False

        # Three parameters of PID controller
        self.__Kp = 0.0
        self.__Ki = 0.0
        self.__Kd = 0.0
        
        # Movement direction of the robot
        self.__direction = "FORWARD"  

        ## Operating mode of the Robot
        self.__mode  = "AUTO"
            
        # Socket type: Internet Socket (IPv4), Protocol: UDP
        self.__server = None
    
    # Methods
    '''Create and assign Socket to ESP32
    Socket type: Internet Socket (IPv4), Protocol: UDP
    '''
    def ESP32_Create_Socket(self):
        ## Socket type: Internet Socket (IPv4), Protocol: UDP
        self.__server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.__server.bind((self.__HOST, self.__PORT))

        print(f"ESP32 is waiting the packet data UDP at port {self.__PORT}...") 

        ## Non-blocking mode: When there is no new data, the program will not be suspended
        self.__server.setblocking(False)
    
    ## Receive data from computer
    def ESP32_Receive_Message(self):
        try:
            ## recvfrom() function receives data from computer
            data, address = self.__server.recvfrom(1024)

            self.__isConfirm = 1

            ## Decode byte data type to string and remove whitespace
            message = data.decode('utf-8').strip()

            ## TH1: Receive message as Kp, Ki, Kd parameters
            if (message.startswith("(PID)")):
                self.__isPIDNew = True
                ''' Process string: 
                Parse message into a list of 3 elements
                Example: message "(PID)Kp:1.000,Ki:0.075,Kd:0.021"
                parameters = message[5:].split(',') = ['Kp:1.000', 'Ki:0.075', 'Kd:0.021']
                '''
                parameters = message[5:].split(',')
                self.__Kp = float(parameters[0][3:])   
                self.__Ki = float(parameters[1][3:])
                self.__Kd = float(parameters[2][3:])

                ''' Send feedback signal
                '''
                string = f"Kp = {self.__Kp}, Ki = {self.__Ki}, Kd = {self.__Kd}"
                self.ESP32_Send_Feedback(message=string, IP_address=address[0], port=address[1])
                print(f"Received: {string} from address {address[0]}:{address[1]}")  ## Debug
            
            ## TH2: Computer sends direction for line follower robot
            elif (message.startswith("(DIR)")):
                ''' Process string
                    Example: message "(DIR)FORWARD"
                    parameters = message[5:] = "FORWARD"
                '''
                self.__isDirectionNew = True
                self.__direction = message[5:]
                print(f"Received: {self.__direction} from address {address[0]}:{address[1]}")  ## Debug

            ## TH3: Send control mode (Auto/Manual)
            elif (message.startswith("(MODE)")):
                ''' Process string
                    Example: message "(MODE)AUTO"
                    parameters = message[6:] = "AUTO"
                '''
                self.__isModeNew = True
                self.__mode = message[6:]
                print(f"Received: {self.__mode} from address {address[0]}:{address[1]}")  ## Debug
            
            ## Remaining cases will throw an error
            else:
                print("The message is not valid!")      ## Debug
                return 
        ## When non-blocking socket doesn't receive new data, it throws OS error exception
        except OSError:
            self.__isConfirm = 0
            
    ## Send feedback on receiving data to computer
    def ESP32_Send_Feedback(self, message="", IP_address=IP_COMPUTER, port=PORT_COMPUTER):
        data = ""
        ## Confirm that transmission session is valid
        if (self.__isConfirm):
            data = f"(Received) {message} from {IP_address}:{port}"
            self.__server.sendto(data.encode('utf-8'), (IP_address, port))
        
        return self.__isConfirm, data
    
    ## Get status flags
    def ESP32_Is_Parameters_New(self):
        temp = self.__isPIDNew
        if (self.__isPIDNew):
            self.__isPIDNew = 0
        return temp
    
    def ESP32_Is_Direction_New(self):
        temp = self.__isDirectionNew
        if (self.__isDirectionNew):
            self.__isDirectionNew = 0
        return temp
        
    def ESP32_Is_Mode_New(self):
        temp = self.__isModeNew
        if (self.__isModeNew):
            self.__isModeNew = 0
        return temp
    
    ## Get data fields
    def ESP32_Get_Parameters(self):
        return (self.__Kp, self.__Ki, self.__Kd)
    
    def ESP32_Get_Direction(self):
        return self.__direction
    
    def ESP32_Get_Mode(self):
        return self.__mode

## Function to connect Wi-fi for ESP32
## NOTE: This function must be called first
def connect_wifi(SSID = "Yen Tinh", PASSWORD = "11081974"):
    ## NOTE: ESP32 can only connect Wi-fi with bandwidth 2.4GHz
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)

    print("Connecting Wi-Fi...")

    ## Loop until getting an IP address
    while not wlan.isconnected():
        time.sleep(0.05)

    ## Get IP address from router
    esp32_ip = wlan.ifconfig()[0]
    print(f"Connect Successfully! IP address: {esp32_ip}")
    
    # Return IP address of ESP32
    return esp32_ip
    
## Test Class ESP32Receiver
if __name__ == "__main__":
    # Parameters to connect Wi-fi
    SSID = "Thanh Cong Home"
    PASSWORD = "12345679"

    # Configure Socket and UDP.
    HOST = "0.0.0.0"  ## IP 0.0.0.0: Listen on ALL network interfaces that this device has
    PORT = 9090
    
    receiver = ESP32Receiver(HOST, PORT)
    connect_wifi(SSID, PASSWORD)
    receiver.ESP32_Create_Socket()
    while True:
        receiver.ESP32_Receive_Message()
        if (receiver.ESP32_Is_Paramters_New()):
            Kp, Ki, Kd = receiver.ESP32_Get_Parameters()
            print(f"Paramters: Kp={Kp:.3f}, Ki={Ki:.3f}, Kd={Kd:.3f}")
        if (receiver.ESP32_Is_Direction_New()):
            direction = receiver.ESP32_Get_Direction()
            print(f"Control direction: {direction}")
        if (receiver.ESP32_Is_Mode_New()):
            mode = receiver.ESP32_Get_Mode()
            print(f"Mode: {mode}")
        
    
