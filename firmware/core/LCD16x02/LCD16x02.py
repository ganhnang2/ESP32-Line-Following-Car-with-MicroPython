'''
    Use LCD16x02 with PCF8574 module with I2C protocol
'''    

from machine import Pin, I2C
import time

class LCD16x02:
    # Constructor
    def __init__(self, sclPin=22, sdaPin=21, lcdAddress=0x27):
        ## Basic configurations
        self.__SCLPin = sclPin
        self.__SDAPin = sdaPin
        self.__lcdAdd = lcdAddress
        
        self.__i2c = I2C(0, scl=Pin(self.__SCLPin), sda=Pin(self.__SDAPin), freq=400000)           # Set I2C with SCL, SDA pins and 400kHz frequency
        
        ## Set pins P0 - P7 corresponding to LCD16x02 pins
        self.__RS = 0            ## RS pin - P0 -> Bit 0
        self.__RW = 1            ## RW pin - P1 -> Bit 1
        self.__EN = 2            ## EN pin - P2 -> Bit 2
        self.__LED = 3           ## Backlight pin - P3 -> Bit 3    
        
        ## Pins D4 - D7 are connected to corresponding pins P4 - P7 of PCF8574
    
    # Methods
    # Helper function to send data
    # -> Takes a data byte and rs argument to indicate sending a command or writing to DDRAM
    def _LCD_Write_Byte(self, data, rs=0):
        dataWrite = 0x00
        dataWrite &= ~(1 << self.__RW)                          ## RW = 0, turn on backlight and rs bit
        dataWrite |= (1 << self.__LED) | (rs << self.__RS)      
        
        ## Split data into High Nibble and Low Nibble
        highNibble = data & 0xF0
        lowNibble  = (data & 0x0F) << 4
        
        ## High nibble 
        dataWrite |= (1 << self.__EN)
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | highNibble]))
        time.sleep_us(10)
        dataWrite &= ~(1 << self.__EN)      ## falling edge on EN pin: HIGH -> LOW to notify LCD of incoming signal
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | highNibble])) 
        time.sleep_us(10)        
        
        ## Low nibble
        dataWrite |= (1 << self.__EN)
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | lowNibble]))
        time.sleep_us(10)
        dataWrite &= ~(1 << self.__EN)      ## falling edge on EN pin: HIGH -> LOW to notify LCD of incoming signal
        self.__i2c.writeto(self.__lcdAdd, bytes([dataWrite | lowNibble]))
        time.sleep_us(10)
    
    # Function to send Command to LCD16x02
    def LCD_Command(self, data):
        self._LCD_Write_Byte(data, rs=0)     ## rs = 0 -> Send command
    
    # Initialize LCD16x02
    def LCD_Begin(self):
        ## After starting LCD, set 8-bit mode to sync with lcd16x02
        ## -> This ensures stability during initialization
        self.LCD_Command(0x33)
        time.sleep_us(50);
	
        ## Set 4-bit mode
        self.LCD_Command(0x32)
        time.sleep_us(50);
        
        ## 2-line display and 5x8 font format
        self.LCD_Command(0x28)
        time.sleep_us(50);
        
        ## Turn on display and cursor; no blinking cursor
        self.LCD_Command(0x0E)
        time.sleep_us(50);
        
        ## Clear all display data
        self.LCD_Command(0x01)
        time.sleep_ms(2);
        
        ## Set display mode -> Cursor automatically shifts right
        self.LCD_Command(0x06)
    
    # Clear all data in LCD and return cursor to original position
    def LCD_Clear_Display(self):
        self.LCD_Command(0x01)		## Clear all display data
        time.sleep_ms(2);
        self.LCD_Command(0x80)		## Return cursor to home position (0,0)
        
    # Move cursor to any position
    def LCD_Set_Cursor(self, row=0, col=0):
        ## NOTE: The address register to set DDRAM has DB7 = 1, so we always have to add 0x80 to the current address
        
        if (row == 0 and col < 16):
            self.LCD_Command((0x0F & col) | 0x80)               ## First row
        ## The second row of DDRAM has starting address 0x40, so we always have to add 0x40
        elif (row == 1 and col < 16):
            self.LCD_Command((0x0F & col) | (0x80 | 0x40))	    ## Second row
    
    # Print individual character
    def LCD_Print_Character(self, data):
        ## Write data to DDRAM
        self._LCD_Write_Byte(data, rs=1)        ## RS = 1 -> Write data to DDRAM
    
    # Print full string
    def LCD_Print_String(self, string=""):
        for ch in string:
            self.LCD_Print_Character(ord(ch))
            
    # Scroll all text to the right
    def LCD_Scrolling_Display(self):
        self.LCD_Command(0x1C);
        time.sleep_ms(100)
    
    # Function to create any character at memory address characterCode in RAM
    def LCD_Create_Character(self, characterCode, customChar):
        ## Set CGRAM address ->  DB5:3 = characterCode << 3, DB2:0 = 0 (Start at row 0 in 5x8 bitmap)
        self.LCD_Command(0x40 | (characterCode << 3))
		            
        ## Write data to each row of 5x8 matrix
        for i in range(8):
            self.LCD_Print_Character(customChar[i])
            time.sleep_us(40)
        
        ## NOTE: Must always return cursor to DDRAM. Otherwise, it will be stuck in CGRAM forever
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
