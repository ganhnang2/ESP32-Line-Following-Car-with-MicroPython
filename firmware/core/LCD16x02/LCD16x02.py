'''
    Sử dụng LCD16x02 với module PCF8574 với giao thức I2C
'''    

from machine import Pin, I2C
import time

class LCD16x02:
    # Constructor
    def __init__(self, sclPin=22, sdaPin=21, lcdAddress=0x27):
        ## Thiết lập các cấu hình cơ bản
        self.__SCLPin = sclPin
        self.__SDAPin = sdaPin
        self.__lcdAdd = lcdAddress
        
        self.__i2c = I2C(0, scl=Pin(self.__SCLPin), sda=Pin(self.__SDAPin), freq=400000)           # Thiết lập I2C với chân SCL, SDA và tần số 400kHz
        
        ## Thiết lập các chân P0 - P7 tương ứng với các chân của LCD16x02
        self.__RS = 0            ## Chân RS - P0 -> Bit 0
        self.__RW = 1            ## Chân RW - P1 -> Bit 1
        self.__EN = 2            ## Chân EN - P2 -> Bit 2
        self.__LED = 3           ## Chân Backlight - P3 -> Bit 3    
        
        ## Các chân D4 - D7 được nối với các chân tương ứng P4 - P7 của PCF8574
    
    # Methods
    # Hàm phụ trợ để gửi dữ liệu đi
    # -> Nhận đối số là một byte data và rs để thể hiện gửi command hay là ghi vào DDRAM
    def _LCD_Write_Byte(self, data, rs=0):
        dataWrite = 0x00
        dataWrite &= ~(1 << self.__RW)                          ## RW = 0, bật backlight và bit rs
        dataWrite |= (1 << self.__LED) | (rs << self.__RS)      
        
        ## Tách dữ liệu thành High Nibble và Low Nibble
        highNibble = data & 0xF0
        lowNibble  = (data & 0x0F) << 4
        
        ## High nibble 
        dataWrite |= (1 << self.__EN)
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | highNibble]))
        time.sleep_us(10)
        dataWrite &= ~(1 << self.__EN)      ## falling edge trên chân EN: HIGH -> LOW to báo LCD rằng có tín hiệu truyền đến
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | highNibble])) 
        time.sleep_us(10)        
        
        ## Low nibble
        dataWrite |= (1 << self.__EN)
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | lowNibble]))
        time.sleep_us(10)
        dataWrite &= ~(1 << self.__EN)      ## falling edge trên chân EN: HIGH -> LOW to báo LCD rằng có tín hiệu truyền đến
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | lowNibble]))
        time.sleep_us(10)
    
    # Hàm gửi Command đến LCD16x02
    def LCD_Command(self, data):
        self._LCD_Write_Byte(data, rs=0)     ## rs = 0 -> Gửi command
    
    # Khởi tạo LCD16x02
    def LCD_Begin(self):
        ## Sau khi khởi động LCD, thiết lập chế độ 8-bit để đồng bộ với lcd16x02
        ## -> Điều này, giúp ổn định khi khởi tạo
        self.LCD_Command(0x33)
        time.sleep_us(50);
	
        ## Thiết lập chế độ 4-bit
        self.LCD_Command(0x32)
        time.sleep_us(50);
        
        ## Màn hình 2 hàng và hiển thị chữ định dạng 5x8
        self.LCD_Command(0x28)
        time.sleep_us(50);
        
        ## Bật toàn bộ màn hình và con trỏ; không nhấp nháy con trỏ
        self.LCD_Command(0x0E)
        time.sleep_us(50);
        
        ## Xóa toàn bộ dữ liệu màn hình
        self.LCD_Command(0x01)
        time.sleep_ms(2);
        
        ## Thiết lập chế độ hiển thị -> Con trỏ tự động dịch sang phải
        self.LCD_Command(0x06)
    
    # Xóa toàn bộ dữ liệu trong LCD và đưa con trỏ về vị trí ban đầu
    def LCD_Clear_Display(self):
        self.LCD_Command(0x01)		## Xóa toàn bộ dữ liệu màn hình
        time.sleep_ms(2);
        self.LCD_Command(0x80)		## Đưa con trỏ trở lại vị trí home (0,0)
        
    # Di chuyển con trỏ đến vị trí bất kỳ
    def LCD_Set_Cursor(self, row=0, col=0):
        ## NOTE: Thanh ghi địa chỉ để thiết lập DDRAM có DB7 = 1 nên ta luôn phải cộng địa chỉ hiện tại với 0x80
        
        if (row == 0 and col < 16):
            self.LCD_Command((0x0F & col) | 0x80)               ## Hàng đầu tiên
        ## Hàng thứ hai của DDRAM có địa chỉ bắt đầu là 0x40 nên ta luôn phải cộng thêm 0x40
        elif (row == 1 and col < 16):
            self.LCD_Command((0x0F & col) | (0x80 | 0x40))	    ## Hàng thứ hai
    
    # In từng ký tự
    def LCD_Print_Character(self, data):
        ## Ghi dữ liệu vào DDRAM
        self._LCD_Write_Byte(data, rs=1)        ## RS = 1 -> Ghi dữ liệu vào DDRAM
    
    # In toàn bộ chuỗi ký tự
    def LCD_Print_String(self, string=""):
        for ch in string:
            self.LCD_Print_Character(ord(ch))
            
    # Dịch toàn bộ chữ sang phải
    def LCD_Scrolling_Display(self):
        self.LCD_Command(0x1C);
        time.sleep_ms(100)
    
    # Hàm tạo ra một ký tự bất kỳ tại ô nhớ có chỉ số characterCode trong RAM
    def LCD_Create_Character(self, characterCode, customChar):
        ## Thiết lập địa chỉ CGRAM ->  DB5:3 = characterCode << 3, DB2:0 = 0 (Bắt đầu tại dòng 0 trong bitmap 5x8)
        self.LCD_Command(0x40 | (characterCode << 3))
		            
        ## Ghi dữ liệu vào mỗi hàng của ma trận 5x8
        for i in range(8):
            self.LCD_Print_Character(customChar[i])
            time.sleep_us(40)
        
        ## NOTE: Luôn phải đưa con trỏ quay trở lại DDRAM. Nếu ko, nó sẽ kẹt mãi trong CGRAM 
        self.LCD_Set_Cursor(0, 0)							

if __name__ == "__main__":
    #------------------------Inits------------------#
    lcd = LCD16x02(sclPin=22, sdaPin=21, lcdAddress=0x27)
    lcd.LCD_Begin()

    Character1 = [0x00, 0x0A, 0x15, 0x11, 0x0A, 0x04, 0x00, 0x00]
    Character2 = [0x04, 0x1F, 0x11, 0x11, 0x1F, 0x1F, 0x1F, 0x1F]
    Character3 = [0x04, 0x0E, 0x0E, 0x0E, 0x1F, 0x00, 0x04, 0x00]
    Character4 = [0x01, 0x03, 0x07, 0x1F, 0x1F, 0x07, 0x03, 0x01]
    Character5 = [0x01, 0x03, 0x05, 0x09, 0x09, 0x0B, 0x1B, 0x18]
    Character6 = [0x0A, 0x0A, 0x1F, 0x11, 0x11, 0x0E, 0x04, 0x04]
    Character7 = [0x00, 0x00, 0x0A, 0x00, 0x04, 0x11, 0x0E, 0x00]
    Character8 = [0x00, 0x0A, 0x1F, 0x1F, 0x0E, 0x04, 0x00, 0x00]

    lcd.LCD_Create_Character(0, Character1)
    lcd.LCD_Create_Character(1, Character2)
    lcd.LCD_Create_Character(2, Character3)
    lcd.LCD_Create_Character(3, Character4)
    lcd.LCD_Create_Character(4, Character5)
    lcd.LCD_Create_Character(5, Character6)
    lcd.LCD_Create_Character(6, Character7)
    lcd.LCD_Create_Character(7, Character8)

    lcd.LCD_Set_Cursor(0, 0)
    lcd.LCD_Print_String("Custom Character")

    lcd.LCD_Set_Cursor(1, 0)
    for i in range(8):
        lcd.LCD_Print_Character(i)
        lcd.LCD_Print_Character(ord(' '))
    
    #----------------------Loop-----------------------#
    while True:
        lcd.LCD_Scrolling_Display()
