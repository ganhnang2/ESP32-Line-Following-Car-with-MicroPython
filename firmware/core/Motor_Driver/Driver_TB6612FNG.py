''' 
    Programming driver IC TB6612FNG for DC Motor
    In the implementation, I have programmed for 4 modes: Short Brake, CCW, CW and Stop
'''

from machine import Pin, PWM
import time

class TB6612Driver:
    # Constructor: Receives 6 arguments where: 3 arguments/motor
    ## 3 arguments: INx1, INx2, PWMx
    ## x: A/B
    def __init__(self, INA1, INA2, PWMA, INB1, INB2, PWMB, STBY=None):
        ## Maximum speed allowed for both motors
        self.__maxSpeed = 65535
        
        ## Store motorA/B speed
        self.__speedA = 0
        self.__speedB = 0
        
        ## Private data fields for both motors
        self.__INA1pin = None
        self.__INA2pin = None
        self.__PWMApin = None
        self.__INB1pin = None
        self.__INB2pin = None
        self.__PWMBpin = None
        self.__STBYpin = None
        
        ## Pinout configuration
        self.Set_Motor_Pins(INA1=INA1, INA2=INA2, PWMA=PWMA, INB1=INB1, INB2=INB2, PWMB = PWMB, STBY=STBY)
    
    # Method        
    def Set_Motor_Pins(self, INA1, INA2, PWMA, INB1, INB2, PWMB, STBY=None):
        ## Private data fields for both motors
        self.__INA1pin = Pin(INA1, Pin.OUT)
        self.__INA2pin = Pin(INA2, Pin.OUT)
        self.__PWMApin = PWM(Pin(PWMA))
        self.__INB1pin = Pin(INB1, Pin.OUT)
        self.__INB2pin = Pin(INB2, Pin.OUT)
        self.__PWMBpin = PWM(Pin(PWMB))
        
        ## By default, PWM frequency is 10kHz
        ## Recommend: 10kHz - 20kHz
        ## Note: IC TB6612FNG only supports up to fPWM = 100kHz
        self.__PWMApin.freq(10000)
        self.__PWMBpin.freq(10000)
        
        ## STBY pin
        if STBY is not None:
            self.__STBYpin = Pin(STBY, Pin.OUT)
            self.__STBYpin.value(1)     ## NOTE: Must always be set HIGH
       
    ## Control motor
    def Control_All_Motors(self, speedA=0, speedB=0):
        self.__speedA = speedA
        self.__speedB = speedB
        
        if (abs(speedA) > self.__maxSpeed):
            self.__speedA = -self.__maxSpeed if speedA < 0 else self.__maxSpeed
        if (abs(speedB) > self.__maxSpeed):
            self.__speedB = -self.__maxSpeed if speedB < 0 else self.__maxSpeed
        self._Control_One_Motor(self.__speedA, self.__INA1pin, self.__INA2pin, self.__PWMApin)
        self._Control_One_Motor(self.__speedB, self.__INB1pin, self.__INB2pin, self.__PWMBpin)
    
    ## Helper funcion of Control_All_Motors()
    ## speed: Motor speed of motorA/B
    ## +) speed < 0: motorx moves backward.
    ## +) speed > 0: motorx moves forward.
    ## +) speed = 0: motorx short brakes
    def _Control_One_Motor(self, speed, IN1pin, IN2pin, PWMpin):
        if (speed < 0):
            IN1pin.value(1)
            IN2pin.value(0)
            PWMpin.duty_u16(-1 * speed)
        elif (speed > 0):
            IN1pin.value(0)
            IN2pin.value(1)
            PWMpin.duty_u16(speed)
        else:
            IN1pin.value(1)
            IN2pin.value(1)
            PWMpin.duty_u16(0)
    
    ## Short Brake
    def Short_Brake(self):
        self.Control_All_Motors(0, 0)
    
    ## Stop completely (Coast)
    def Coast(self):
        self.__INA1pin.value(0)
        self.__INA2pin.value(0)
        self.__PWMApin.duty_u16(0)
        
        self.__INB1pin.value(0)
        self.__INB2pin.value(0)
        self.__PWMBpin.duty_u16(0)
            
    ## Set max speed
    def Set_Max_Speed(self, maxSpeed=65535):
        if (maxSpeed > 65535):
            maxSpeed = 65535
        self.__maxSpeed = maxSpeed

## Test TB6612Driver class
if __name__ == "__main__":
    INA1pin = 16 
    INA2pin = 17
    PWMApin = 5
    STBYpin = 4
    INB1pin = 18
    INB2pin = 19
    PWMBpin = 21
    
    print("Initialize object of class TB6612Driver")
    ## Create object of TB5512Driver class
    driverMotor = TB6612Driver(INA1=INA1pin, INA2=INA2pin, PWMA=PWMApin, INB1=INB1pin, INB2=INB2pin, PWMB=PWMBpin, STBY=STBYpin)
    
    while True:
        ## Turn left, right
        driverMotor.Control_All_Motors(32768, 0)
        print("Turn on Motor1!")
        time.sleep_ms(1000)
        driverMotor.Control_All_Motors(0, 32768)
        print("Turn on Motor2!")
        
        ## Brake both motors
        driverMotor.Control_All_Motors(0,32768)
        time.sleep(5)
    