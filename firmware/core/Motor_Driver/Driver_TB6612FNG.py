''' 
    Lập trình driver IC TB6612FNG cho DC Motor
    Trong phần triển khai, tôi đã lập trình cho 4 chế độ: Short Brake, CCW, CW và Stop
'''

from machine import Pin, PWM
import time

class TB6612Driver:
    # Constructor: Nhận 6 đối số trong đó: 3 đối số/motor
    ## 3 đối số: INx1, INx2, PWMx
    ## x: A/B
    def __init__(self, INA1, INA2, PWMA, INB1, INB2, PWMB, STBY=None):
        ## Tốc độ tối đa được cho phép cả 2 motor
        self.__maxSpeed = 65535
        
        ## Lưu trữ tốc độ motorA/B
        self.__speedA = 0
        self.__speedB = 0
        
        ## Trường dữ liệu private cho cả 2 motor
        self.__INA1pin = None
        self.__INA2pin = None
        self.__PWMApin = None
        self.__INB1pin = None
        self.__INB2pin = None
        self.__PWMBpin = None
        self.__STBYpin = None
        
        ## Cấu hình sơ đồ chân
        self.Set_Motor_Pins(INA1=INA1, INA2=INA2, PWMA=PWMA, INB1=INB1, INB2=INB2, PWMB = PWMB, STBY=STBY)
    
    # Method        
    def Set_Motor_Pins(self, INA1, INA2, PWMA, INB1, INB2, PWMB, STBY=None):
        ## Trường dữ liệu private cho cả 2 motor
        self.__INA1pin = Pin(INA1, Pin.OUT)
        self.__INA2pin = Pin(INA2, Pin.OUT)
        self.__PWMApin = PWM(Pin(PWMA))
        self.__INB1pin = Pin(INB1, Pin.OUT)
        self.__INB2pin = Pin(INB2, Pin.OUT)
        self.__PWMBpin = PWM(Pin(PWMB))
        
        ## Mặc định, tần số PWM là 10kHz
        ## Recommend: 10kHz - 20kHz
        ## Chú ý: IC TB6612FNG chỉ hỗ trợ tối đa tần số fPWM = 100kHz
        self.__PWMApin.freq(10000)
        self.__PWMBpin.freq(10000)
        
        ## STBY pin
        if STBY is not None:
            self.__STBYpin = Pin(STBY, Pin.OUT)
            self.__STBYpin.value(1)     ## NOTE: Luôn luôn phải set HIGH
       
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
    ## speed: Tốc độ motor of motorA/B
    ## +) speed < 0: motorx di chuyển ngược.
    ## +) speed > 0: motorx di chuyển thuận.
    ## +) speed = 0: motorx phanh gấp (short brake)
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
    
    ## Dừng lại hoàn toàn (Coast)
    def Coast(self):
        self.__INA1pin.value(0)
        self.__INA2pin.value(0)
        self.__PWMApin.duty_u16(0)
        
        self.__INB1pin.value(0)
        self.__INB2pin.value(0)
        self.__PWMBpin.duty_u16(0)
            
    ## Thiết lập tốc độ tối đa
    def Set_Max_Speed(self, maxSpeed=65535):
        if (maxSpeed > 65535):
            maxSpeed = 65535
        self.__maxSpeed = maxSpeed

## Test lớp TB6612Driver
if __name__ == "__main__":
    INA1pin = 16 
    INA2pin = 17
    PWMApin = 5
    STBYpin = 4
    INB1pin = 18
    INB2pin = 19
    PWMBpin = 21
    
    print("Khởi tạo đối tượng của class TB6612Driver")
    ## Tạo ra đối tượng của lớp TB5512Driver
    driverMotor = TB6612Driver(INA1=INA1pin, INA2=INA2pin, PWMA=PWMApin, INB1=INB1pin, INB2=INB2pin, PWMB=PWMBpin, STBY=STBYpin)
    
    while True:
        ## Rẽ trái, phải
        driverMotor.Control_All_Motors(32768, 0)
        print("Bật Motor1!")
        time.sleep_ms(1000)
        driverMotor.Control_All_Motors(0, 32768)
        print("Bật Motor2!")
        
        ## Phanh cả 2 motor
        driverMotor.Control_All_Motors(0,32768)
        time.sleep(5)
    