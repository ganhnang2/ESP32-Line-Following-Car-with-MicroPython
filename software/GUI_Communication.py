'''
    Chương trình này tạo giao diện GUI để giao tiếp với ESP32. 
    Sau đó, chúng ta có thể điều chỉnh ba tham số Kp, Ki, Kd của Bộ điều khiển PID.
    
    Programmer: Nguyen Hai Nam
'''

import tkinter as tk                    # Tạo GUI
import Computer_Transmitter as cpt      # Giao tiếp với ESP32 (cpt - computer transmitter)
from tkinter import messagebox

# Hằng số - Phạm vi điều chỉnh cho các tham số PID
RESOLUTION = 0.01
START_VALUE = 0.0
END_VALUE = 10

# Địa chỉ IP riêng và cổng của ESP32
IP_ESP32 = "172.20.10.2"
PORT_ESP32 = 9090               # Máy tính gửi dữ liệu đến cổng 9090 của ESP32
TIMEOUT = 1.0

# Chu kỳ gửi lệnh khi nhấn giữ nút điều khiển (ms)
SEND_INTERVAL = 100

IP_COMPUTER = "192.168.1.40"
PORT_COMPUTER = 9099

class GUI:
    # Constructor
    def __init__(self):
        ## Tạo instance của lớp ComputerTransmitter
        self.transmitter = cpt.ComputerTransmitter(host=IP_COMPUTER, port=PORT_COMPUTER, timeout=TIMEOUT)
        
        ## Ba tham số điều chỉnh Kp, Ki, Kd
        self.Kp = 0
        self.Ki = 0
        self.Kd = 0
        
        ## Lựa chọn chế độ điều khiển
        self.mode = None  

        ## Header, message của gói dữ liệu gửi xuống EPS32
        self.__header = None
        self.__message = None  
        
        ## Biến được sử dụng cho mục đích gửi liên tục khi nhấn nút
        self.holdJob = None             ## Lưu trữ ID của lần bấm nút trước đó
        self.currentDirection = None    ## Hướng điều khiển được bấm

        ## Tạo cửa sổ window
        self.root = tk.Tk()
        self.root.title("GUI for Tuning PID")
        self.root.geometry("500x600")
        tk.Label(self.root, text="Tuning PID", font=("Arial", 18), justify="center").pack()

        ''' Sliders
            sliderFrame
            Ba thanh trượt tương ứng với ba tham số Kp, Ki, Kd
            +) Giá trị: 0 - 10 với độ phân giải 0.01
            +) Khi giá trị thay đổi, tkinter sẽ tự động gọi hàm command
            Sử dụng từ khóa 'lambda' để tạo hàm callback - lambda val, parameter = "Kp": self.tuning_paramter
            -> Điều này giúp truyền hai đối số vào hàm tuning_parameter
        '''
        self.sliderFrame = tk.Frame(self.root)
        
        # Kp
        self.slider_Kp = tk.Scale(self.sliderFrame, from_=START_VALUE, to=END_VALUE, orient=tk.HORIZONTAL, length = 200,
                                  label="Propotional - Kp",
                                  resolution=RESOLUTION, 
                                  command=lambda val, par = "Kp": self.tuning_paramter(par, val))
        self.slider_Kp.set(0.0)        ## Set the default value: 0.0
        self.slider_Kp.pack(padx=10, pady=10)

        # Ki
        self.slider_Ki = tk.Scale(self.sliderFrame, from_=START_VALUE, to=END_VALUE, orient=tk.HORIZONTAL, length = 200, 
                                  label="Integral - Ki",
                                  resolution=RESOLUTION, 
                                  command=lambda val, par = "Ki": self.tuning_paramter(par, val))
        self.slider_Ki.set(0.0)        ## Set the default value: 0.0
        self.slider_Ki.pack(padx=10, pady=10)

        # Kd
        self.slider_Kd = tk.Scale(self.sliderFrame, from_=START_VALUE, to=END_VALUE, orient=tk.HORIZONTAL, length = 200, 
                                  label="Deriative - Kd",
                                  resolution=RESOLUTION, 
                                  command=lambda val, par = "Kd": self.tuning_paramter(par, val))
        self.slider_Kd.set(0.0)        ## Set the default value: 0.0
        self.slider_Kd.pack(padx=10, pady=10)

        self.sliderFrame.pack()

        ''' Button
            buttonFrame
            - Hai nút Send / Clear buttons (Hàng 0)
            +) Send: Gửi ba tham số điều chỉnh
            +) Clear: Đặt lại tất cả tham số về mặc định
            - Hai nút radioButton để lựa chọn chế độ Auto/Mannual
            +) Auto: Xe line tự dò line
            +) Mannual: Điều chỉnh hướng thông qua GUI
        '''
        self.buttonFrame = tk.Frame(self.root)
        self.buttonFrame.columnconfigure(0, weight=1)
        self.buttonFrame.columnconfigure(1, weight=1)

        self.mode = tk.IntVar()

        ## Tạo nút gửi ba tham số điều chỉnh
        self.sendButton = tk.Button(self.buttonFrame, text="Send", font=("Arial", 16), command=self.transmit_tuning_parameters)
        ## Nút reset tất cả tham số
        self.clearButton = tk.Button(self.buttonFrame, text="Clear", font=('Arial', 16), command=self.reset_parameter)
        ## Lựa chọn chế độ (self.mode = 0 -> Auto , 1 -> Mannual)
        self.autoButton = tk.Radiobutton(self.buttonFrame, text="Auto", variable=self.mode, font=("Arial", 12),
                                         value=0,
                                         command=self.choose_mode)
        self.mannualButton = tk.Radiobutton(self.buttonFrame, text="Manual", variable=self.mode, font=("Arial", 12),
                                         value=1,
                                         command=self.choose_mode)

        self.sendButton.grid(row=0, column=0)
        self.clearButton.grid(row=0, column=1)
        self.autoButton.grid(row=1, column=0)
        self.mannualButton.grid(row=1, column=1)
        
        self.buttonFrame.pack(padx=10, pady=10)

        self.root.protocol("WM_DELETE_WINDOW", self.is_closing)

        tk.Label(self.root, text="Control Buttons", font=("Arial", 18), justify="center").pack()

        '''
            Control Frame
            4 nút tương ứng với 4 chế độ: FORWARD, REVERSED, LEFT, RIGHT
        '''
        self.controlFrame = tk.Frame(self.root)
        self.controlFrame.columnconfigure(0, weight=1)
        self.controlFrame.columnconfigure(1, weight=1)
        self.forwardButton = tk.Button(self.controlFrame, text="FORWARD", font=('Arial', 16))                                    
        self.reversedButton = tk.Button(self.controlFrame, text="REVERSED", font=('Arial', 16))                                  
        self.leftButton = tk.Button(self.controlFrame, text="LEFT", font=('Arial', 16))                      
        self.rightButton = tk.Button(self.controlFrame, text="RIGHT", font=('Arial', 16))
        self.stopButton = tk.Button(self.controlFrame, text="STOP", font=('Arial', 16))
                                       
        self.forwardButton.grid(row=0, column=0, sticky=tk.E + tk.W)
        self.reversedButton.grid(row=0, column=1, sticky=tk.E + tk.W)
        self.leftButton.grid(row=1, column=0, sticky=tk.E + tk.W)
        self.rightButton.grid(row=1, column=1, sticky=tk.E + tk.W)
        self.stopButton.grid(row=2, column=0, sticky=tk.E + tk.W)

        self.controlFrame.pack(fill="x")
        
        # Gán sự kiện nhấn giữ / thả nút
        self.bind_hold_button(self.forwardButton, "FORWARD")
        self.bind_hold_button(self.reversedButton, "REVERSED")
        self.bind_hold_button(self.leftButton, "LEFT")
        self.bind_hold_button(self.rightButton, "RIGHT")
        self.bind_hold_button(self.stopButton, "STOP")
                                    
        self.root.mainloop()
    
    # Methods
    ##------------------------Lựa chọn chế độ----------------------##
    def choose_mode(self):
        header = "(MODE)"
        message = "MANUAL" if self.mode.get() == 1 else "AUTO"
        self.sending_data(header=header, message=message)

    ##------------------------Điều chỉnh tham số Kp, Ki, Kd-----------------##
    def tuning_paramter(self, parameter, value):
        if (parameter=="Kp"):
            self.Kp = float(value)
        elif (parameter=="Ki"):
            self.Ki = float(value)
        else:
            self.Kd = float(value)
    
    ##--------------------Gửi lệnh điều khiển hướng đi của robot------------------##
    def controling_direction(self, mode):
        header = "(DIR)"
        self.sending_data(header=header, message=mode)
        
    ##------------------------Hàm xử lý nút nhấn----------------------##
    ## Bắt đầu gửi liên tục khi nhấn giữ nút
    def start_hold_button(self, mode):
         # Chỉ cho phép điều khiển tay khi đang ở MANUAL
        if self.mode.get() != 1:
            messagebox.showwarning("Warning", "Please choose MANUAL mode first!")
            return

        # Nếu trước đó có lịch lặp, hủy đi
        self.stop_hold_button()
        
        # Cập nhật hướng điều khiển
        self.currentDirection = mode

        # Gửi dữ liệu hướng điều khiển xuống ESP32
        self.controling_direction(mode)

        # Bắt đầu vòng lặp gửi liên tục
        self.schedule_hold_send()
    
    ## Lên lịch gửi tiếp lệnh đang được giữ
    def schedule_hold_send(self):
        if self.currentDirection is not None:
            self.controling_direction(self.currentDirection)
            ## Khi bạn bấm nút: Gán cho lần gửi hiện tại một ID xác định 
            ## và sau khoảng thời gian SEND_INTERVAL thì lại gọi hàm schedule_hold_send()
            self.holdJob = self.root.after(SEND_INTERVAL, self.schedule_hold_send)   
   

    ## Dừng gửi khi thả nút
    def stop_hold_button(self, event=None):
        self.currentDirection = None
        if self.holdJob is not None:
            self.root.after_cancel(self.holdJob)           ## Nếu bạn thả nút thì lịch gửi dữ liệu tiếp theo sẽ bị hủy -> Việc gửi dữ liệu dừng lại
            self.holdJob = None

    ## Gán sự kiện nhấn giữ/thả cho từng nút
    def bind_hold_button(self, button, mode):
        ## Ở đây, lambda tạo ra một hàm trung gian để truyền đối số mode vào hàm start_hold_button()
        button.bind("<ButtonPress-1>", lambda event: self.start_hold_button(mode))    
        button.bind("<ButtonRelease-1>", self.stop_hold_button)

    ##--------------------------Các hàm gửi dữ liệu-----------------------------##
    ## Truyền các tham số Kp, Ki, Kd 
    def transmit_tuning_parameters(self):
        ## Format: Kp:{:.3f},Ki:{:.3f}, Kd:{:.3f}
        ## Example: message = "Kp:1.000,Ki:0.075,Kd:0.021"
        ## Gửi ba tham số đến ESP32
        header = "(PID)"
        message = str("Kp:{:.3f},Ki:{:.3f},Kd:{:.3f}".format(self.Kp, self.Ki, self.Kd))
        isConfirm, announce = self.sending_data(header=header, message=message)

        ## Gửi dữ liệu thất bại
        if (isConfirm == 0):
            messagebox.showerror("Falied", announce)
        ## Xác nhận rằng ESP32 đã nhận được thông báo
        else:
            messagebox.showinfo("Success", announce)

    ## Thông điệp được gửi đến ESP32
    def sending_data(self, header, message):  
        isConfirm, announce = self.transmitter.Computer_Send_Message(header=header, message=message, 
                                                                    IP_Receiver=IP_ESP32,
                                                                    PORT_Receiver=PORT_ESP32,
                                                                    ACK=True if header == "(PID)" else False)
        return isConfirm, announce
        
    ## Đặt lại tất cả tham số về mặc định
    def reset_parameter(self):
        self.slider_Kp.set(0.0)        ## Đặt giá trị mặc định: 0.0
        self.slider_Ki.set(0.0)        ## Đặt giá trị mặc định: 0.0
        self.slider_Kd.set(0.0)        ## Đặt giá trị mặc định: 0.0
    
    ##-------------------------------Hàm xác nhận------------------##
    ## Hỏi xác nhận khi đóng GUI.
    def is_closing(self):
        '''
            messagebox.askyesno(): Có / Không
            Trả về True nếu chọn Có. Ngược lại là Không.
        '''
        if messagebox.askyesno(title="Quit?", message="Do you really want to quit?"):
            self.root.destroy()
    

if __name__ == "__main__":
    GUI()
