'''
    This program is implemented for Advanced Programming EMA 2043 1
    -> Uses PID controller to adjust the wheel direction
'''

from machine import Pin, PWM
import ESP32_Receiver_new as rcv
import Line_sensor as sensor
import Driver_TB6612FNG as driver
import LCD16x02 as LCD
import PID_Controller as PID
import time

def main():
    ##===================================================##
    ##----------------------Inits------------------------##
    ##===================================================##
    
    #-----------------Built-In LED---------------------#
    builtInLED = Pin(2, Pin.OUT)
    builtInLED.value(0)                 
    
    #-------------------------Wi-Fi Connection----------------------#
    SSID = "Thanh Cong Home"
    PASSWORD = "12345679"

    # Socket and UDP configuration.
    HOST = "0.0.0.0"    ## IP 0.0.0.0: Listen to all computers and devices on LAN/Internet
    PORT = 9090         ## Receive data at PORT 9090 of ESP32
    receiver = rcv.ESP32Receiver(HOST, PORT)
    esp32_ip = rcv.connect_wifi(SSID, PASSWORD)
    receiver.ESP32_Create_Socket()
    builtInLED.value(1)         ## Turn on Built-In LED to indicate Wi-Fi connection is complete

    #------------------------Motors 1/2------------------------------#
    ## Pinout configuration
    INA1pin = 13
    INA2pin = 12    
    PWMApin = 14
    STBYpin = None    
    INB1pin = 16
    INB2pin = 17
    PWMBpin = 4

    ## Create object of TB6612Driver class
    motorDriver = driver.TB6612Driver(INA1=INA1pin, INA2=INA2pin, PWMA=PWMApin, INB1=INB1pin, INB2=INB2pin, PWMB=PWMBpin, STBY=STBYpin)
    
    ## Motor
    leftMotorSpeed = 0          ## Motor Left
    rightMotorSpeed = 0         ## Motor Right
    motorDriver.Control_All_Motors(0, 0)
    
    ## Maximum speed
    maxMotorSpeed = 52430       ## Maximum speed = 80% * Actual maximum speed
    
    ## Base speed = 1/2 * maximum speed
    baseMotorSpeed = 26214       

    ## Select operating mode for line follower robot
    mode = "AUTO"            ## Operating mode
    direction = None 

    #-----------------------------PID Controller-----------------------#
    Kp, Ki, Kd = 0.0, 0.0, 0.0
    dt = 0.010                          ## sampling time: 10ms
    dt_us = dt * 1000000                ## sampling time: 10000us
    lastError = 0.0   
    lastPosition = 0.0
    
    ## Two constants to prevent integral windup
    MAX_WIND_UP_VALUE = 2000
    MIN_WIND_UP_VALUE = -2000
    
    ## Create object of PIDController class
    controller = PID.PIDController(Kp=Kp, Ki=Ki, Kd=Kd, samplingTime=dt, maxWindUp=MAX_WIND_UP_VALUE, minWindUp=MIN_WIND_UP_VALUE)    
    position = 0
    
    ##----------------------Timer----------------------##
    ## Timer
    lastUpdate = time.ticks_us()
    
    ## Set line loss time interval
    LOST_LINE_TIME    = 300
    LOSS_LINE_TIME_US = LOST_LINE_TIME * 1000              ## 300ms = 300.000us
    
    ## Store timestamp for line loss
    lossLineTimer = None

    #--------------------------8 line sensors--------------------------#
    NUMBER_OF_SENSORS = 8
    
    # Data received from sensors
    data = None
    
    ## Weights assigned to each sensor (Left to right)
    weights =  [-3500, -2500, -1500, -500, 500, 1500, 2500, 3500]
    
    sensorPins = [27, 26, 25, 33, 32, 5, 18, 19]
    
    ## Create object of LineSensor class
    lineSensor = sensor.LineSensor(sensorPins=sensorPins, numberOfSensors=NUMBER_OF_SENSORS, weights=weights)
    
    #----------------------------LCD16x02------------------------------#
    ## LCD16x02 connection
    lcd = LCD.LCD16x02(sclPin=22, sdaPin=21, lcdAddress=0x27)
    lcd.LCD_Begin()
    lastLCDUpdate = time.ticks_us()
    LCD_PERIOD = 100                    ## Display on LCD after 100ms interval
    LCD_PERIOD_US = LCD_PERIOD * 1000      
    text_row1 = ""
    text_row2 = ""
    
    #----------------------Wait for start signal---------------------#
    # Display ESP32 IP address
    text_row1 = "IP: " + esp32_ip
    text_row2 = "Waiting..."
    
    # Wait until receiving Kp, Ki, Kd parameters from computer
    while(receiver.ESP32_Is_Parameters_New() == False):
        receiver.ESP32_Receive_Message()     ## Always call to receive instructions from computer
        lcd.LCD_Set_Cursor(0, 0)        ## Move to the first row
        lcd.LCD_Print_String(text_row1)
        lcd.LCD_Set_Cursor(1, 0)        ## Move to the second row
        lcd.LCD_Print_String(text_row2)
    
    Kp, Ki, Kd = receiver.ESP32_Get_Parameters()
    controller.Set_Parameters(Kp=Kp, Ki=Ki, Kd=Kd)           ## Set new parameters
    
    # Start line following
    text_row2 = "Ready..."
    lcd.LCD_Set_Cursor(1, 0)        
    lcd.LCD_Print_String(text_row2)
    time.sleep_ms(500)            # Wait 0.5s
    
    ##===================================================##
    ##----------------------Loop-------------------------##
    ##===================================================##
    while (True):
        receiver.ESP32_Receive_Message()     ## Always call to receive instructions from computer
        
        ## Receive tuning parameters from computer
        if (receiver.ESP32_Is_Parameters_New()):
            Kp, Ki, Kd = receiver.ESP32_Get_Parameters()
            controller.Set_Parameters(Kp=Kp, Ki=Ki, Kd=Kd)           ## Set new parameters
        
        ## Receive operating mode from computer
        if (receiver.ESP32_Is_Mode_New()):
            mode = receiver.ESP32_Get_Mode()
            lcd.LCD_Clear_Display()     # Clear entire screen to print new data on LCD16x02
        
        now = time.ticks_us()
        
        ###--------------------------LCD Update-----------------###
        ## Update velocities of 2 motors and line sensor value on LCD16x02
        if time.ticks_diff(now, lastLCDUpdate) >= (LCD_PERIOD_US):
            lastLCDUpdate = now
            lcd.LCD_Set_Cursor(0, 0)        ## Move to the first row
            lcd.LCD_Print_String(text_row1)
            lcd.LCD_Set_Cursor(1, 0)        ## Move to the second row
            lcd.LCD_Print_String(text_row2)
        
        ##-----------------------------AUTO MODE------------------------##
        ## Robot automatically follows the line
        if (mode == "AUTO"):
            ###--------------------------PID Controller-----------------###
            ## Program performs sampling every 10ms
            if time.ticks_diff(now, lastUpdate) >= (dt_us):
                lastUpdate = now
            
                position = lineSensor.Calculate_Position()
                
                if position is not None:
                    lossLineTimer = None            ## If robot detects line, reset timestamp 
                    error = position - 0            ## setpoint = 0
                    lastPosition = position
                ## If line is not detected
                else:
                    ## NOTE: This if statement is used to mark the first line loss event.
                    ## Without this line, the line timestamp would reset continuously
                    if (lossLineTimer is None):
                        lossLineTimer = now     ## Store timestamp
                    
                    ## Check if the allowable line loss time interval has been exceeded?
                    if (time.ticks_diff(now, lossLineTimer) >= LOSS_LINE_TIME_US):
                        leftMotorSpeed = 0
                        rightMotorSpeed = 0
                        motorDriver.Control_All_Motors(leftMotorSpeed, rightMotorSpeed)        
                        continue
                    error = -7000 if lastPosition < 0 else 7000  # Kp = 33.04, Ki = 0.0, Kd = 26.79
                    # error = -7000 if lastPosition < 0 else 7000  # Kp = 23.75, Ki = 0.0, Kd = 10.71
           
                ## Output value
                output = controller.Calculate_Output(error, lastError)
            
                ## Store current error
                lastError = error
            
                ## Set speed of 2 motors
                leftMotorSpeed  = baseMotorSpeed + int(output)
                rightMotorSpeed = baseMotorSpeed - int(output)
            
                ## Clamping output
                if (leftMotorSpeed > maxMotorSpeed):
                    leftMotorSpeed  = maxMotorSpeed
                if (rightMotorSpeed > maxMotorSpeed):
                    rightMotorSpeed = maxMotorSpeed
                if (leftMotorSpeed < 0):
                    leftMotorSpeed = 0
                if (rightMotorSpeed < 0):
                    rightMotorSpeed = 0
                
                data = lineSensor.Get_Sensor_Values()         ## Line sensor value
                text_row1 = f"L:{leftMotorSpeed:+05}R:{rightMotorSpeed:+05}"
                text_row2 = f"Raw:{data:08b}"
                motorDriver.Control_All_Motors(leftMotorSpeed, rightMotorSpeed)

        ##-----------------------------MANUAL MODE------------------------##
        ## User controls the car via computer
        elif (mode == "MANUAL"):
            if (receiver.ESP32_Is_Direction_New()):
                direction = receiver.ESP32_Get_Direction()
            
            ## Process returned directions
            if (direction == "FORWARD"):
                leftMotorSpeed = baseMotorSpeed
                rightMotorSpeed = baseMotorSpeed
            elif (direction == "REVERSED"):
                leftMotorSpeed = -1 * baseMotorSpeed
                rightMotorSpeed = -1 * baseMotorSpeed
            elif (direction == "LEFT"):
                leftMotorSpeed = baseMotorSpeed
                rightMotorSpeed = baseMotorSpeed + 10000
            elif (direction == "RIGHT"):
                leftMotorSpeed = baseMotorSpeed + 10000
                rightMotorSpeed = baseMotorSpeed
            elif (direction == "STOP"):
                leftMotorSpeed = 0
                rightMotorSpeed = 0
            else:
                motorDriver.Control_All_Motors(0, 0)
                direction = "STOP"
                continue
               
            text_row1 = f"MODE: MANUAL"
            text_row2 = f"L:{leftMotorSpeed:+05}R:{rightMotorSpeed:+05}"
            motorDriver.Control_All_Motors(leftMotorSpeed, rightMotorSpeed)
        ##--------------------------OTHER MODES----------------------------##
        ## If mode is not defined, stop the car
        else:
            motorDriver.Control_All_Motors(0, 0)
            continue
            
if __name__ == "__main__":
    main()
