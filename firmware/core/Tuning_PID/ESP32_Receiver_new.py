'''
    ESP32 nhận dữ liệu từ máy tính qua UDP
    +) Địa chỉ IP trong module này là địa chỉ IP riêng từ
    +) Module này được upload vào ESP32
    
    Định dạng thông điệp mà ESP32 nhận từ máy tính có cấu trúc như sau:  
    {Header}{Data}
    +) Header:
    (PID): Gửi ba tham số tinh chỉnh Kp, Ki, Kd
    (DIR): Gửi các lệnh điều hướng của robot dò line
    (MODE): Lựa chọn chế độ hoạt động cho xe dò line
    +) Data:
    Với lệnh PID: [Kp, Ki, Kd]
    Với lệnh DIR: FORWARD/REVERSED/LEFT/RIGHT
    Với lệnh MODE: AUTO/MANUAL
    
    Ví dụ: Gửi lệnh DIR với hướng đi FORWARD thì cấu trúc thông điệp sẽ có dạng như sau:
    message = "(DIR)FORWARD"
'''
import socket
import network
import time

# Địa chỉ IP mạng cục bộ và port của ESP32
IP_ESP32 = "192.168.2.152"
PORT_ESP32 = 9090               # Máy tính gửi dữ liệu đến cổng PORT 9090 của ESP32
TIMEOUT = 1.0

# Địa chỉ IP mạng cục bộ và port của Computer
IP_COMPUTER = "192.168.2.142"
PORT_COMPUTER = 9099            # Máy tính truyền thông điệp đến ESP32 cổng PORT 9099 của máy tính

class ESP32Receiver:
    # Constructor
    def __init__(self, host="0.0.0.0", port=9090):
        # Cấu hình Socket và UDP
        self.__HOST = host  ## IP 0.0.0.0: Lắng nghe tất cả các địa chỉ IP từ các mạng cục bộ khác nhau
        self.__PORT = port

        # Cờ này đảm bảo rằng dữ liệu tránh được gửi đi gửi lại nhiều lần
        self.__isDirectionNew = False
        self.__isPIDNew = False
        self.__isModeNew = False

        # isConfirm: Xác nhận xem phiên truyền (tranmission) thành công hay thất bại
        self.__isConfirm = False

        # Ba tham số của bộ điều khiển PID
        self.__Kp = 0.0
        self.__Ki = 0.0
        self.__Kd = 0.0
        
        # Hướng di chuyển của robot
        self.__direction = "FORWARD"  

        ## Chế độ hoạt động của Robot
        self.__mode  = "AUTO"
            
        # Socket type: Internet Socker (IPv4), Protocol: UDP
        self.__server = None
    
    # Methods
    '''Tạo và gán Socket vào ESP32
    Socket type: Internet Socker (IPv4), Protocol: UDP
    '''
    def ESP32_Create_Socket(self):
        ## Socket type: Internet Socker (IPv4), Protocol: UDP
        self.__server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.__server.bind((self.__HOST, self.__PORT))

        print(f"ESP32 is waiting the packet data UDP at port {self.__PORT}...") 

        ## Chế độ Non-blocking: Khi không có dữ liệu mới thì chương trình sẽ không bị treo
        self.__server.setblocking(False)
    
    ## Nhận dữ liệu từ máy tính
    def ESP32_Receive_Message(self):
        try:
            ## Hàm recvfrom() nhận dữ liệu từ máy tính
            data, address = self.__server.recvfrom(1024)

            self.__isConfirm = 1

            ## Mã hóa kiểu dữ liệu byte thành string và loại bỏ khoảng trắng
            message = data.decode('utf-8').strip()

            ## TH1: Nhận thông điệp là các tham số Kp, Ki, Kd
            if (message.startswith("(PID)")):
                self.__isPIDNew = True
                ''' Xử lý chuỗi ký tự: 
                Phân tích message thành một list gồm 3 phần tử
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
            
            ## TH2: Máy tính gửi hướng đi của robot dò line
            elif (message.startswith("(DIR)")):
                ''' Xử lý chuỗi ký tự
                    Example: message "(DIR)FORWARD"
                    parameters = message[5:] = "FORWARD"
                '''
                self.__isDirectionNew = True
                self.__direction = message[5:]
                print(f"Received: {self.__direction} from address {address[0]}:{address[1]}")  ## Debug

            ## TH3: Gửi chế độ điều khiển (Auto/Mannual)
            elif (message.startswith("(MODE)")):
                ''' Xử lý chuỗi ký tự
                    Example: message "(MODE)AUTO"
                    parameters = message[6:] = "AUTO"
                '''
                self.__isModeNew = True
                self.__mode = message[6:]
                print(f"Received: {self.__mode} from address {address[0]}:{address[1]}")  ## Debug
            
            ## Các trường hợp còn lại sẽ sinh ra lỗi
            else:
                print("The message is not valid!")      ## Debug
                return 
        ## Khi socket non-blocking không nhận dữ liệu mới, nó sẽ ném exception OS error
        except OSError:
            self.__isConfirm = 0
            
    ## Gửi phản hồi về việc nhận dữ liệu đến máy tính
    def ESP32_Send_Feedback(self, message="", IP_address=IP_COMPUTER, port=PORT_COMPUTER):
        data = ""
        ## Xác nhận rằng phiên truyền hợp lệ
        if (self.__isConfirm):
            data = f"(Received) {message} from {IP_address}:{port}"
            self.__server.sendto(data.encode('utf-8'), (IP_address, port))
        
        return self.__isConfirm, data
    
    ## Nhận các cờ trạng thái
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
    
    ## Nhận các trường dữ liệu
    def ESP32_Get_Parameters(self):
        return (self.__Kp, self.__Ki, self.__Kd)
    
    def ESP32_Get_Direction(self):
        return self.__direction
    
    def ESP32_Get_Mode(self):
        return self.__mode

## Hàm kết nối Wi-fi cho ESP32
## NOTE: Hàm này phải được gọi đầu tiên
def connect_wifi(SSID = "Yen Tinh", PASSWORD = "11081974"):
    ## NOTE: ESP32 can only connect Wi-fi with bandwidth 2.4GHz
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)

    print("Connecting Wi-Fi...")

    ## Lặp đến tận khi lấy được địa chỉ IP
    while not wlan.isconnected():
        time.sleep(0.05)

    ## Lấy địa chỉ IP từ router
    esp32_ip = wlan.ifconfig()[0]
    print(f"Connect Successfully! IP address: {esp32_ip}")
    
    # Trả về địa chỉ IP của ESP32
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
        
    
