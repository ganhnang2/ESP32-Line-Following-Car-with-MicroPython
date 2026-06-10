'''
    Chương trình này được triển khai cho Lập trình nâng cao EMA 2043 1
    -> Sử dụng bộ điều khiển PID để điều chỉnh hướng bánh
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
    
    #-------------------------Kết nối Wi-fi----------------------#
    SSID = "Thanh Cong Home"
    PASSWORD = "12345679"

    # Cấu hình Socket và UDP.
    HOST = "0.0.0.0"    ## IP 0.0.0.0: Lắng nghe tất cả các máy tính mọi thiết bị trong mạng LAN/Internet
    PORT = 9090         ## Nhận dữ liệu tại PORT 9090 của ESP32
    receiver = rcv.ESP32Receiver(HOST, PORT)
    esp32_ip = rcv.connect_wifi(SSID, PASSWORD)
    receiver.ESP32_Create_Socket()
    builtInLED.value(1)         ## Bật LED Built-In để báo hiệu rằng việc kết nối Wifi hoàn tất

    #------------------------Motors 1/2------------------------------#
    ## Cấu hình sơ đồ chân
    INA1pin = 13
    INA2pin = 12    
    PWMApin = 14
    STBYpin = None    
    INB1pin = 16
    INB2pin = 17
    PWMBpin = 4

    ## Tạo ra đối tượng của lớp TB6612Driver 
    motorDriver = driver.TB6612Driver(INA1=INA1pin, INA2=INA2pin, PWMA=PWMApin, INB1=INB1pin, INB2=INB2pin, PWMB=PWMBpin, STBY=STBYpin)
    
    ## Motor
    leftMotorSpeed = 0          ## Motor Left
    rightMotorSpeed = 0         ## Motor Right
    motorDriver.Control_All_Motors(0, 0)
    
    ## Maximum speed
    maxMotorSpeed = 52430       ## Tốc độ tối đa = 80% * Tốc độ tối đa thực tế
    
    ## Tốc độ nền baseMotorSpeed = 1/2 * tốc độ tối đa
    baseMotorSpeed = 26214       

    ## Lựa chọn chế độ hoạt động cho robot dò line
    mode = "AUTO"            ## Chế độ hoạt động
    direction = None 

    #-----------------------------Bộ điều khiển PID-----------------------#
    Kp, Ki, Kd = 0.0, 0.0, 0.0
    dt = 0.010                          ## sampling time: 10ms
    dt_us = dt * 1000000                ## sampling time: 10000us
    lastError = 0.0   
    lastPosition = 0.0
    
    ## Hai hằng số để chống bão hòa tích phân
    MAX_WIND_UP_VALUE = 2000
    MIN_WIND_UP_VALUE = -2000
    
    ## Tạo ra đối tượng của lớp PIDController
    controller = PID.PIDController(Kp=Kp, Ki=Ki, Kd=Kd, samplingTime=dt, maxWindUp=MAX_WIND_UP_VALUE, minWindUp=MIN_WIND_UP_VALUE)    
    position = 0
    
    ##----------------------Timer----------------------##
    ## Timer
    lastUpdate = time.ticks_us()
    
    ## Thiết lập khoảng thời gian mất line
    LOST_LINE_TIME    = 300
    LOSS_LINE_TIME_US = LOST_LINE_TIME * 1000              ## 300ms = 300.000us
    
    ## Lưu trữ timestamp cho lần mất line
    lossLineTimer = None

    #--------------------------8 line sensors--------------------------#
    NUMBER_OF_SENSORS = 8
    
    # Dữ liệu được nhận về từ cảm biến
    data = None
    
    ## Trọng số gán cho từng con cảm biến (Trái qua phải)
    weights =  [-3500, -2500, -1500, -500, 500, 1500, 2500, 3500]
    
    sensorPins = [27, 26, 25, 33, 32, 5, 18, 19]
    
    ## Tạo ra đối tượng của lớp LineSensor
    lineSensor = sensor.LineSensor(sensorPins=sensorPins, numberOfSensors=NUMBER_OF_SENSORS, weights=weights)
    
    #----------------------------LCD16x02------------------------------#
    ## Kết nối LCD16x02
    lcd = LCD.LCD16x02(sclPin=22, sdaPin=21, lcdAddress=0x27)
    lcd.LCD_Begin()
    lastLCDUpdate = time.ticks_us()
    LCD_PERIOD = 100                    ## Sau khoảng thời gian 100ms thì hiển thị lên LCD
    LCD_PERIOD_US = LCD_PERIOD * 1000      
    text_row1 = ""
    text_row2 = ""
    
    #----------------------Chờ tín hiệu khởi động---------------------#
    # Hiển thị địa chỉ IP của ESP32
    text_row1 = "IP: " + esp32_ip
    text_row2 = "Waiting..."
    
    # Đợi đến tận khi nhận được dữ liệu về tham số Kp, Ki, Kd từ máy tính
    while(receiver.ESP32_Is_Parameters_New() == False):
        receiver.ESP32_Receive_Message()     ## Luôn luôn gọi để nhận chỉ thị từ máy tính
        lcd.LCD_Set_Cursor(0, 0)        ## Di chuyển đến hàng đầu tiên
        lcd.LCD_Print_String(text_row1)
        lcd.LCD_Set_Cursor(1, 0)        ## Di chuyển đến hàng thứ hai
        lcd.LCD_Print_String(text_row2)
    
    Kp, Ki, Kd = receiver.ESP32_Get_Parameters()
    controller.Set_Parameters(Kp=Kp, Ki=Ki, Kd=Kd)           ## Thiết lập các tham số mới
    
    # Bắt đầu thực hiện việc dò line
    text_row2 = "Ready..."
    lcd.LCD_Set_Cursor(1, 0)        
    lcd.LCD_Print_String(text_row2)
    time.sleep_ms(500)            # Đợi 0.5s
    
    ##===================================================##
    ##----------------------Loop-------------------------##
    ##===================================================##
    while (True):
        receiver.ESP32_Receive_Message()     ## Luôn luôn gọi để nhận chỉ thị từ máy tính
        
        ## Nhận tham số tuning từ máy tính
        if (receiver.ESP32_Is_Parameters_New()):
            Kp, Ki, Kd = receiver.ESP32_Get_Parameters()
            controller.Set_Parameters(Kp=Kp, Ki=Ki, Kd=Kd)           ## Thiết lập các tham số mới
        
        ## Nhận chế độ hoạt động từ máy tính
        if (receiver.ESP32_Is_Mode_New()):
            mode = receiver.ESP32_Get_Mode()
            lcd.LCD_Clear_Display()     # Xóa toàn bộ màn hình để in dữ liệu mới lên LCD16x02
        
        now = time.ticks_us()
        
        ###--------------------------LCD Update-----------------###
        ## Cập nhật vận tốc của 2 motor và giá trị của cảm biến dò line lên LCD16x02
        if time.ticks_diff(now, lastLCDUpdate) >= (LCD_PERIOD_US):
            lastLCDUpdate = now
            lcd.LCD_Set_Cursor(0, 0)        ## Di chuyển đến hàng đầu tiên
            lcd.LCD_Print_String(text_row1)
            lcd.LCD_Set_Cursor(1, 0)        ## Di chuyển đến hàng thứ hai
            lcd.LCD_Print_String(text_row2)
        
        ##-----------------------------AUTO MODE------------------------##
        ## Robot tự động dò theo đường line
        if (mode == "AUTO"):
            ###--------------------------PID Controller-----------------###
            ## Chương trình thực hiện lấy mẫu mỗi 10ms
            if time.ticks_diff(now, lastUpdate) >= (dt_us):
                lastUpdate = now
            
                position = lineSensor.Calculate_Position()
                
                if position is not None:
                    lossLineTimer = None            ## Nếu robot phát hiện line thì reset timestamp 
                    error = position - 0            ## setpoint = 0
                    lastPosition = position
                ## Nếu không dò thấy đường line
                else:
                    ## NOTE: Dòng lệnh if này được sử dụng để đánh dấu sự kiện mất line đầu tiên.
                    ## Nếu mà không có dòng này thì timestamp của line sẽ reset liên tục
                    if (lossLineTimer is None):
                        lossLineTimer = now     ## Lưu trữ timestamp
                    
                    ## Kiểm tra xem đã vượt qua khoảng thời gian cho phép mất line không?
                    if (time.ticks_diff(now, lossLineTimer) >= LOSS_LINE_TIME_US):
                        leftMotorSpeed = 0
                        rightMotorSpeed = 0
                        motorDriver.Control_All_Motors(leftMotorSpeed, rightMotorSpeed)        
                        continue
                    error = -7000 if lastPosition < 0 else 7000  # Kp = 33.04, Ki = 0.0, Kd = 26.79
                    # error = -7000 if lastPosition < 0 else 7000  # Kp = 23.75, Ki = 0.0, Kd = 10.71
           
                ## Giá trị đầu ra
                output = controller.Calculate_Output(error, lastError)
            
                ## Lưu trữ sai số hiện tại
                lastError = error
            
                ## Thiết lập tốc độ của 2 motor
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
                
                data = lineSensor.Get_Sensor_Values()         ## Giá trị cảm biến dò line
                text_row1 = f"L:{leftMotorSpeed:+05}R:{rightMotorSpeed:+05}"
                text_row2 = f"Raw:{data:08b}"
                motorDriver.Control_All_Motors(leftMotorSpeed, rightMotorSpeed)

        ##-----------------------------MANNUAL MODE------------------------##
        ## Người dùng điều khiển xe qua máy tính
        elif (mode == "MANUAL"):
            if (receiver.ESP32_Is_Direction_New()):
                direction = receiver.ESP32_Get_Direction()
            
            ## Xử lý những hướng được trả về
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
               
            text_row1 = f"MODE: MANNUAL"
            text_row2 = f"L:{leftMotorSpeed:+05}R:{rightMotorSpeed:+05}"
            motorDriver.Control_All_Motors(leftMotorSpeed, rightMotorSpeed)
        ##--------------------------OTHER MODES----------------------------##
        ## Nếu mode không được xác định thì dừng xe lại
        else:
            motorDriver.Control_All_Motors(0, 0)
            continue
            
if __name__ == "__main__":
    main()
