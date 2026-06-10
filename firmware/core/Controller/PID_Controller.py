'''
    Thư viện này được sử dụng để triển khai thuật toán PID. 
    Các biến private được sử dụng bao gồm:
    +) Kp, Ki, Kd: Các tham số Kp, Ki, Kd
    +) error, lastError: Lưu trữ sai số hiện tại và sai số các lần trước đó
    
    Chúng gồm 4 method:
    +) Calculate_Output(): Tính toán tín hiệu đầu ra
    +) Set_Parameters(): Điều chỉnh các thông số Kp, Ki, Kd
    +) Set_Wind_Up_Value(): Điều chỉnh các giá trị chống bão hòa tích phân
    +) Get_Parameters(): Nhận các thông số Kp, Ki, Kd
'''

class PIDController:
    def __init__(self, Kp=0.0, Ki=0.0, Kd=0.0, maxWindUp=1000, minWindUp=-1000, samplingTime=0.005):
        # Ba tham số Kp, Ki, Kd
        self.__Kp = Kp
        self.__Ki = Ki
        self.__Kd = Kd
        
        # Hai hằng số để chống tích lũy sai số của khâu I (anti windup) 
        self.__maxWindUp = maxWindUp
        self.__minWindUp = minWindUp
        
        # Sai số
        self.__error = 0.0
        self.__lastError = 0.0
        
        # Sampling times
        self.__dt = 0.005     # Default: 5ms
        
        self.__P = 0.0
        self.__I = 0.0
        self.__D = 0.0
    
    def Calculate_Output(self, error, lastError):
        self.__P = error
        self.__I += error * self.__dt
        self.__D = (error - lastError) / self.__dt
        
        ## Anti wind-up
        if (self.__I < self.__maxWindUp):
            self.__I =  self.__maxWindUp
        elif (self.__I > self.__minWindUp):
            self.__I = self.__minWindUp
        
        output = self.__Kp * self.__P + self.__Ki * self.__I +  self.__Kd * self.__D
        self.__lastError = error
        
        return output
        
    def Set_Parameters(self, Kp, Ki, Kd):
        self.__Kp = Kp if (Kp >= 0.0) else self.__Kp
        self.__Ki = Ki if (Ki >= 0.0) else self.__Ki
        self.__Kd = Kd if (Kd >= 0.0) else self.__Kd
        
    def Set_Wind_Up_Value(self, maxValue, minValue):
        self.__maxWindUp = maxValue
        self.__minWindUp = minValue
    
    def Get_Parameters(self):
        return self.__Kp, self.__Ki, self.__Kd