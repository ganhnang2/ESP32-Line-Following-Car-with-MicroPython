'''
    Máy tính đã truyền ba tham số Kp, Ki và Kd để tinh chỉnh Bộ điều khiển PID thông qua UDP
    → Script này được chạy trên máy tính
    Định dạng thông điệp sẽ được cấu trúc như sau:  
    {Header}{Data}
    +) Header:
    (PID): Gửi ba tham số tinh chỉnh Kp, Ki, Kd
    (DIR): Gửi các lệnh điều hướng của robot dò line
    (MODE): Lựa chọn chế độ hoạt động cho xe dò line
    +) Data:
    Với lệnh PID: [Kp, Ki, Kd]
    Với lệnh DIR: FORWARD/REVERSED/LEFT/RIGHT
    Với lệnh MODE: AUTO/MANUAL
'''

import socket
import time

class ComputerTransmitter:
    #--------------------Constructor-------------------#
    def __init__(self, host="0.0.0.0", port=9090, timeout=1.0):
        # Địa chỉ IP và port riêng tư
        self.__HOST = host                 
        self.__PORT = port                 
        self.__timeout = timeout                 

        # Socket UDP
        self.client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    #--------------------Method-------------------#
    ''' Hàm này có nhiệm vụ gửi dữ liệu xuống ESP32
    Nhận các đối số bao gồm:
        - Header: Tiêu đề 
        - message: Nội dung của thông điệp được gửi
        - IP_Receiver, PORT_Receiver: Địa chỉ IP và cổng PORT của phía nhận (ESP32)
        - ACK: Được phép nhận tín hiệu phản hồi từ ESP32 hay không
    '''
    def Computer_Send_Message(self, header="(PID)", message="Kp:0.000,Ki:0.000,Kd:0.000", 
                                IP_Receiver="0.0.0.0",
                                PORT_Receiver=9090, 
                                ACK=False):
        ## Đặt thời gian timeout để tránh treo chương trình khi ESP32 không gửi phản hồi
        ## NOTE: Thiết lập timeout ở đây để tránh lỗi luôn bị timeout
        self.client.settimeout(self.__timeout)

        ## Định dạng thông điệp (Format)
        string = f"{header}{message}"
        self.client.sendto(string.encode('utf-8'), (IP_Receiver, PORT_Receiver))
        print(f"(From computer) Sent packet \"{string}\" to {IP_Receiver}:{PORT_Receiver}")      ## (Debug)
        
        if (ACK == True):
            isConfirm, announce = self.Computer_Receive_Data()
            return isConfirm, announce    
        else:
            return 1, "No ACK requested" 
    
    def Computer_Receive_Data(self):
        isConfirm = 0           # Xác nhận xem phiên truyền thành công hay không?
        announce = ""           # Lưu trữ phản hồi nhận được từ ESP32
        
        try:
            data, address = self.client.recvfrom(1024)
            announce = "(From ESP32)" + " " + str(data.decode('utf-8'))
            isConfirm = 1
            # print(f"{announce}")      ## (Debug)
        except socket.timeout:
            ## Sau 1s, kể từ lúc đợi dữ liệu thì chương trình sẽ ném ra exception timeout
            announce = "Error: Failed to receive response from ESP32!"
            # print(f"{announce}")      ## (Debug)
        return isConfirm, announce  


