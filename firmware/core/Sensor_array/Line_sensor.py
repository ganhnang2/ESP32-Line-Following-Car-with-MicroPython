'''
    Class LineSensor được viết cho 8 con cảm biến phát hiện line
    -> Trong module này, ta tiết kiệm chân bằng cách đầu vào 8 con cảm biến nối vào
    IC 74HC165. Khi này, dùng giao thức SPI để đọc dữ liệu từ IC này.
    Method:
    +) Set_Sensor_Pins(): Thiết lập chế độ chân INPUT cho toàn bộ cảm biến
    +) Calculate_Position(): Tính toán vị trí thực tế của xe dò line
    
    Programmer: Nguyen Hai Nam
'''
from machine import Pin

class LineSensor:
    def __init__(self, sensorPins=None, numberOfSensors=8, weights = None):
        ## Số lượng cảm biến
        self.__numberOfSensors = numberOfSensors               
        ## Lưu trữ cấu hình chân của từng cảm biến
        self.__sensorPinsMode = [None] * self.__numberOfSensors
        ## Trọng số gán cho mỗi con cảm biến
        self.__weights =  weights
        ## Lưu trữ vị trí được tính toán
        self.__position = 0.0
        ## Lưu trữ giá trị của từng con cảm biến
        self.__sensorValues = [0] * self.__numberOfSensors
        
        self.Set_Sensor_Pins(sensorPins, numberOfSensors)
        
    ## Thiết lập chế độ INPUT cho tất cả các cảm biến
    def Set_Sensor_Pins(self, sensorPins=None, numberOfSensors=8):
        self.__numberOfSensors = numberOfSensors
        
        if sensorPins is not None:
            for i in range(numberOfSensors):
                self.__sensorPinsMode[i] = Pin(sensorPins[i], Pin.IN)
    
    ## Tính toán vị trí dựa theo trọng số được gán cho mỗi cảm biến
    def Calculate_Position(self):
        ## Tổng trọng số tính toán được
        weightSum = 0.0
        ## Đếm số lượng cảm biến phát hiện line
        sensorCount = 0
        for i in range(self.__numberOfSensors):
            val = self.__sensorPinsMode[i].value()
            self.__sensorValues[i] = val
            
            ## Nếu phát hiện đường line
            if (val == 1):
               weightSum += self.__weights[i]
               sensorCount += 1
        
        ## Trong trường hợp mất line thì trả về None để báo hiệu mất line -> Hàm main() sẽ xử lý trường hợp này
        if (sensorCount == 0):
            return None
        
        ## Nếu cả 8 cảm biến phát hiện đường line -> Đến ngã tư thì mặc định đi thẳng
        if (sensorCount == self.__numberOfSensors):
            self.__position = 0
        else:
            self.__position = weightSum/sensorCount
        return self.__position
    
    ## Trả về một byte gồm 8 giá trị của cảm biến
    def Get_Sensor_Values(self):
        sensorByte = 0x00
        for i in range (self.__numberOfSensors):
            if self.__sensorValues[i] == 1:
                sensorByte |= (1 << i)
                
        return sensorByte

## Test class LineSensor
if __name__ == "__main__":
    NUMBER_OF_SENSORS = 8
    
    # Dữ liệu được nhận về từ cảm biến
    data = None
    
    ## Trọng số gán cho từng con cảm biến (Trái qua phải)
    weights =  [-3500, -2500, -1500, -500, 500, 1500, 2500, 3500]
    
    ## Chân lắp cho con cảm biến (chỉ số 0 - cảm biến bên trái nhất, 7 - bên phải nhất)
    sensorPins = [27, 26, 25, 33, 32, 5, 18, 19]
    
    lineSensor = LineSensor(sensorPins, NUMBER_OF_SENSORS, weights)
    
    while (True):
        ## Tính toán vị trí của robot so với đường line
        position = lineSensor.Calculate_Position()   
        inputs = lineSensor.Get_Sensor_Values()
        if position is not None:
            print("Trạng thái các chân (D7 -> D0): 0b{:08b}".format(inputs))
            print(f"Position: {position}")
        else:
            print("The robot lost the line!")