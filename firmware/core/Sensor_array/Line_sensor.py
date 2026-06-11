'''
    LineSensor Class is written for 8 line detection sensors
    -> In this module, we save pins by connecting the inputs of 8 sensors to
    IC 74HC165. Then, use SPI protocol to read data from this IC.
    Method:
    +) Set_Sensor_Pins(): Set INPUT pin mode for all sensors
    +) Calculate_Position(): Calculate actual position of the line follower car
    
    Programmer: Nguyen Hai Nam
'''
from machine import Pin

class LineSensor:
    def __init__(self, sensorPins=None, numberOfSensors=8, weights = None):
        ## Number of sensors
        self.__numberOfSensors = numberOfSensors               
        ## Store pin configuration for each sensor
        self.__sensorPinsMode = [None] * self.__numberOfSensors
        ## Weight assigned to each sensor
        self.__weights =  weights
        ## Store calculated position
        self.__position = 0.0
        ## Store value of each sensor
        self.__sensorValues = [0] * self.__numberOfSensors
        
        self.Set_Sensor_Pins(sensorPins, numberOfSensors)
        
    ## Set INPUT mode for all sensors
    def Set_Sensor_Pins(self, sensorPins=None, numberOfSensors=8):
        self.__numberOfSensors = numberOfSensors
        
        if sensorPins is not None:
            for i in range(numberOfSensors):
                self.__sensorPinsMode[i] = Pin(sensorPins[i], Pin.IN)
    
    ## Calculate position based on weight assigned to each sensor
    def Calculate_Position(self):
        ## Total calculated weight sum
        weightSum = 0.0
        ## Count number of sensors detecting line
        sensorCount = 0
        for i in range(self.__numberOfSensors):
            val = self.__sensorPinsMode[i].value()
            self.__sensorValues[i] = val
            
            ## If line is detected
            if (val == 1):
               weightSum += self.__weights[i]
               sensorCount += 1
        
        ## In case of losing line, return None to indicate line loss -> main() function will handle this case
        if (sensorCount == 0):
            return None
        
        ## If all 8 sensors detect line -> At intersection, default to go straight
        if (sensorCount == self.__numberOfSensors):
            self.__position = 0
        else:
            self.__position = weightSum/sensorCount
        return self.__position
    
    ## Return a byte consisting of 8 sensor values
    def Get_Sensor_Values(self):
        sensorByte = 0x00
        for i in range (self.__numberOfSensors):
            if self.__sensorValues[i] == 1:
                sensorByte |= (1 << i)
                
        return sensorByte

## Test LineSensor class
if __name__ == "__main__":
    NUMBER_OF_SENSORS = 8
    
    # Data received from sensors
    data = None
    
    ## Weights assigned to each sensor (Left to right)
    weights =  [-3500, -2500, -1500, -500, 500, 1500, 2500, 3500]
    
    ## Pins installed for sensors (index 0 - leftmost sensor, 7 - rightmost)
    sensorPins = [27, 26, 25, 33, 32, 5, 18, 19]
    
    lineSensor = LineSensor(sensorPins, NUMBER_OF_SENSORS, weights)
    
    while (True):
        ## Calculate position of robot relative to the line
        position = lineSensor.Calculate_Position()   
        inputs = lineSensor.Get_Sensor_Values()
        if position is not None:
            print("Pin states (D7 -> D0): 0b{:08b}".format(inputs))
            print(f"Position: {position}")
        else:
            print("The robot lost the line!")