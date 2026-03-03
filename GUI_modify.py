# 学号识别
import re
import os
import glob
import PIL  # 直接将Image库到过来会报错（应该是库冲突）
import shutil
import cv2
import numpy as np
from torchvision import transforms, datasets
import torch
from torch.utils.data import DataLoader
import torchvision.models as models
from torch import nn
from tkinter import *
from tkinter.filedialog import *
import math
from pandas import cut
import xlwings as xw

# --------------  学号识别、答题卡裁剪、预处理、预测、统计都各封装成了一个类  -------------------
#   题目的数量和答案都是全局变量
#   学号识别里面又嵌套着3个操作的类


class Application(Frame):
    """ 一个经典的GUI程序的类的写法 """
    # master ---- 窗口对象
    def __init__(self, master=None):
        # 调用父类的构造方法,创建一个大组件（Frame）
        super().__init__(master)
        self.master = master
        # 调用布局管理器
        self.pack()
        # 文档创建构造器
        self.createWidet()

    def createWidet(self):
        # 打开主目录
        Button(self, text='点击选择试卷识别主目录', command=self.home_directory, font=('宋体', 16)).grid(row=0, column=0, columnspan=2, pady=20)
        # 选择扫描位置文件夹
        Button(self, text='点击选择扫描答题卡存储的文件夹', command=self.scan, font=('宋体', 16)).grid(row=1, column=0, columnspan=2, pady=(0, 20))
        # 选择权重
        # Button(self, text='点击模型权重路径', command=self.weight, font=('宋体', 16)).grid(row=2, column=0, columnspan=2, pady=(0,20))
        # 提示选择各题目数量
        Label(self, text='请在下面再次选择各题目数量', font=('宋体', 16)).grid(row=3, column=0, columnspan=2, pady=(20, 0))
        # 跳转选择答案按钮
        Button(self, text='点击选择题目答案', command=self.require_answer, font=('宋体', 17)).grid(row=7, column=0, columnspan=2, pady=(25, 20))

        # 创建3个装题目数量的变量
        global select_number, determine_number, subjectivity_number
        # # 创建2个变量装题目答案
        # global select_answer, determine_answer

        # 读取选择题、判断题、大题数量
        # 定义选择题读取
        self.select_label = Label(self, text='选择题数量:', font=('宋体', 16))
        self.select_label.grid(row=4, column=0, pady=(20, 15))  # 设置与上面间距40（加上上面设置的），与下面15（然后下面所有都是15）

        select_number = StringVar()  # 定义接收选择题变量
        self.select_entry = Entry(self, textvariable=select_number)
        self.select_entry.grid(row=4, column=1, padx=(5, 50), pady=(20, 15))

        # 定义判断题读取
        self.determine_label = Label(self, text='判断题数量:', font=('宋体', 16))
        self.determine_label.grid(row=5, column=0, pady=(15, 15))

        determine_number = StringVar()  # 判断题接收变量
        self.determine_entry = Entry(self, textvariable=determine_number)
        self.determine_entry.grid(row=5, column=1, padx=(5, 50), pady=(15, 15))

        # 定义大题读取
        self.subjectivity_label = Label(self, text='大题数量:', font=('宋体', 16))
        self.subjectivity_label.grid(row=6, column=0, pady=(15, 15))

        subjectivity_number = StringVar()  # 大题接收变量
        self.subjectivity_entry = Entry(self, textvariable=subjectivity_number)
        self.subjectivity_entry.grid(row=6, column=1, padx=(5, 50), pady=(15, 15))

    # 打开主目录
    def home_directory(self):
        global home_dir  # 定义主目录文件夹
        home_dir = askdirectory(title='上传主目录', initialdir='E:/')  # 打开文件夹

    # 打开扫描文件夹
    def scan(self):
        global scan_dir  # 扫描主目录文件夹
        scan_dir = askdirectory(title='扫描文件夹', initialdir='E:/')
        print(scan_dir)

    # 选择权重文件
    # def weight(self):
        # global model_path
        # model_path = askopenfilename(title='权重文件路径', initialdir='E:/', filetypes=[('文件', '.pth')])

    # 跳转到选择答案界面
    def require_answer(self):
        # 清空所有组件
        for widget in self.winfo_children():
            widget.destroy()

        # 修改题目数量变量，将他们将转化成能用的
        global select_number, determine_number, subjectivity_number

        #   进行转化
        select_number = int(select_number.get())
        determine_number = int(determine_number.get())
        subjectivity_number = int(subjectivity_number.get())

        # 定义选择题组件
        Label(self, text='选择题答案', font=('黑体', 16)).grid(row=0, column=0, columnspan=10)
        # 定义存储答案的字典
        global select_answer, determine_answer
        select_answer = {}
        determine_answer = {}
        for i in range(select_number):
            row = i // 2 + 1  # 每行放2道题，行号由题号除以2的结果决定(从0开始用这个可以实现前面一个数和后面一个数结果一样)
            column_offset = (i % 2) * 5  # 当为奇数时结果为0，为偶数时结果为5

            # 设置题号
            Label(self, text=f'{i + 1}.').grid(row=row, column=column_offset, padx=(10, 10), sticky=W)

            # 动态定义变量名并初始化为空字符串
            var = StringVar(value=" ")  # 这是一个实例化不是简单赋值

            # 动态创建变量，并将var的值初始化给每一个变量
            setattr(self, f'select_{i + 1}', var)

            # 如果是第一列的最后一个选项 'D'，增加右侧间距；如果是第二列的最后一个选项 'D'，增加到判断题的间距50像素
            if column_offset == 0:
                padx_value = (10, 30)
            else:
                padx_value = (10, 50)

            setattr(self, f's{i + 1}_A',
                    Radiobutton(self, text='A', value='A', variable=getattr(self, f'select_{i+1}')).grid(row=row, column=column_offset + 1,
                                                                              padx=(10, 10), sticky=W))
            setattr(self, f's{i + 1}_B',
                    Radiobutton(self, text='B', value='B', variable=getattr(self, f'select_{i+1}')).grid(row=row, column=column_offset + 2,
                                                                              padx=(10, 10), sticky=W))
            setattr(self, f's{i + 1}_C',
                    Radiobutton(self, text='C', value='C', variable=getattr(self, f'select_{i+1}')).grid(row=row, column=column_offset + 3,
                                                                              padx=(10, 10), sticky=W))
            setattr(self, f's{i + 1}_D',
                    Radiobutton(self, text='D', value='D', variable=getattr(self, f'select_{i+1}')).grid(row=row, column=column_offset + 4,
                                                                              padx=padx_value, sticky=W))

            if i == select_number - 1:
                select_row = row

        # 定义判断题组件：
        Label(self, text='判断题答案', font=('黑体', 16)).grid(row=0, column=10, columnspan=10)

        for i in range(determine_number):
            row = i // 2 + 1  # 每行放2道题，行号由题号除以2的结果决定
            column_offset = 10 + (i % 2) * 5  # 每道题占用5列，列号偏移, 从第11列开始

            # 设置题号(在选择题的基础上)
            Label(self, text=f'{i + select_number + 1}.').grid(row=row, column=column_offset, padx=(10, 10), sticky=W)

            # 动态定义变量名并初始化为空字符串
            var = StringVar(value=" ")
            setattr(self, f'determine_{i + select_number + 1}', var)

            # 设置判断题选项 "对" 和 "错"
            setattr(self, f'd{i + 1}_T',
                    Radiobutton(self, text='对', value='T', variable=getattr(self, f'determine_{i + select_number + 1}')).grid(row=row, column=column_offset + 1,
                                                                              padx=(10, 10), sticky=W))
            setattr(self, f'd{i + 1}_F',
                    Radiobutton(self, text='错', value='F', variable=getattr(self, f'determine_{i + select_number + 1}')).grid(row=row, column=column_offset + 2,
                                                                              padx=(10, 10), sticky=W))
            # 将最后的行数提出来
            if i == determine_number - 1:
                determine_row = row

        # 选出最长下面的那一行，然后设置选择答案组件
        if select_row > determine_row:
            Button(self, text='点击选择题目答案', command=self.score, font=('宋体', 17)).grid(row=select_row + 1, column=3,columnspan=10,pady=(30, 30))
        else:
            Button(self, text='点击选择题目答案', command=self.score, font=('宋体', 17)).grid(row=select_row + 1,column=3, columnspan=10,pady=(30, 30))

    # 读取分数
    def score(self):
        # 清空所有组件
        for widget in self.winfo_children():
            widget.destroy()

        # 判断题分数
        Label(self, text='每道选择题分数:', font=('宋体', 16)).grid(row=0, column=1, pady=(20, 15))
        self.select_score = StringVar()
        Entry(self, textvariable=self.select_score).grid(row=0, column=2, padx=(5, 50), pady=(20, 15))

        # 判断题分数
        Label(self, text='每道判断题分数:', font=('宋体', 16)).grid(row=1, column=1, pady=(20, 15))
        self.determine_score = StringVar()
        Entry(self, textvariable=self.determine_score).grid(row=1, column=2, padx=(5, 50), pady=(20, 15))

        # 大题分数（假设有10道大题）
        self.subjectivity_score = []  # 存储每个大题输入框的引用

        go = 2  # 控制行数
        Label(self, text='每道大题分数:', font=('宋体', 16)).grid(row=2, column=1, pady=(20, 15))
        for i in range(1, subjectivity_number+1):
            go += 1  # 行数增加
            arrange = 0  # 定义列数控制
            # 如果是右边那一列
            if i % 2 == 0:
                arrange = 2
                go -= 1

            Label(self, text=f'第{i+select_number + determine_number}题分数:', font=('宋体', 16)).grid(row=go, column=arrange, pady=(5, 5))
            score_single = StringVar()
            entry = Entry(self, textvariable=score_single)
            entry.grid(row=go, column=arrange + 1, padx=(5, 50), pady=(5, 5))
            self.subjectivity_score.append(score_single)

        # 提交按钮
        Button(self, text="开始改卷", command=self.change_the_roll, font=('宋体', 18)).grid(row=go + 1, column=1,columnspan=2,pady=(20, 20))

    # ******************* 试卷答案读取、改卷 *********************
    def change_the_roll(self):

        # 获取并转化为有效数据
        self.select_score = int(self.select_score.get())
        self.determine_score = int(self.determine_score.get())
        self.subjectivity_score = [int(i.get()) for i in self.subjectivity_score]

        # # 关闭tk窗口
        # self.master.destroy()

        # 重新声明一下全局变量，避免警告
        global select_number
        global determine_number
        global subjectivity_number

        # 将上面选择、判断题答案的结果全部加到列表里面
        for i in range(select_number):
            select_answer[f'xuan_ze_{i + 1}'] = getattr(self, f'select_{i + 1}').get()
        for i in range(determine_number):
            determine_answer[f'pan_duan_{i + select_number + 1}'] = getattr(self, f'determine_{i + select_number + 1}').get()  # 加select_number即让判断题题题目在选择题基础上叠加
        print(select_answer, '\n', determine_answer)

        #   模型权重文件
        self.model_path = os.path.join(home_dir, 'sample', 'Fine_tuning', '最优模型.pth')

        # 进行学号识别
        route_student = mkdir_train(route=home_dir, path='student_id')  # 创建学号识别总文件夹并返回文件夹路径
        print('主文件夹路径为 ----- ', home_dir)
        student_cropping = Student_cropping(route=route_student, madel_path=self.model_path)  # 学号识别结果

        # 开始改卷
        #   进行裁剪
        route = mkdir_train(route=home_dir, path='test_paper')  # 试卷识别总目录
        print('裁剪的文件夹路径为 ---- ', route)
        cropping_test = Cropping_test(route=route, test_dict=student_cropping.test_idx)
        #   进行预处理
        img_pretreatment_test = Img_pretreatment_test(route, cropping_test.input_cropping)  # 返回最后处理出来的文件夹名字
        #   改卷
        overall_forecast = Overall_forecast(model_path=self.model_path,
                                            test_data_path=os.path.join(route, img_pretreatment_test.input_pretreatment),
                                            select_score=self.select_score,
                                            determine_score=self.determine_score)

        #   进行统计
        statistics = Statistics(select_correct_dict=overall_forecast.select_correct_dict,  # 选择题正确字典
                                determine_correct_dict=overall_forecast.determine_correct_dict,  # 判断题正确字典
                                subjectivity_dict=overall_forecast.subjectivity_dict,  # 大题每道题分数字典
                                final_scores=overall_forecast.final_scores,  # 总分列表
                                people_number=overall_forecast.people_number,  # 人数
                                subjectivity_score=self.subjectivity_score,  # 大题满分列表
                                question_type_scores=overall_forecast.question_type_scores)  # 每种题型分数情况


def mkdir_train(route, path):
    # 创建完整的要创建的文件夹路径
    folder_path = os.path.join(route, path)
    # 判断是否有了这个文件夹
    if os.path.exists(folder_path):
        for file in os.listdir(folder_path):
            # 生成一个完整的带图片的路径
            file_path = os.path.join(folder_path, file)
            # 判断是否是个文件，是就删掉
            if os.path.isfile(file_path):
                os.remove(file_path)
            # 判断是否是个文件夹，是就连文件夹和下面的文件一起删除
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
    # 没有就创建一个文件夹
    else:
        os.makedirs(folder_path)

    return folder_path  # 返回文件夹路径


# 学号识别：
# *************** 这个文件是对试卷中的学号进行预测，将裁剪、预处理、预测都放到了一起 **************************
class Student_cropping:

    def __init__(self, route, madel_path):
        # 这两个是总接收，接收完后要一个个传给每个操作
        self.route = route  # 学号识别文件夹
        self.madel_path = madel_path
        self.start()

    # 裁剪类
    class Cropping_student:

        def __init__(self, route):
            self.route = route  # 学号识别文件夹
            self.start_cropping()

        # ************************** 裁剪函数定义 ****************************
        # 图片旋正函数
        def rotate(self, scan_route, Before_Treatment):
            # -------------------------  对扫描出来的图片进行转正  -------------------------------
            # 创建存放旋正后图片文件夹：
            mkdir_train(route=self.route, path=Before_Treatment)
            # 读取image文件夹下的所有jpg照片路径
            img_list = glob.glob(os.path.join(scan_route, '*jpg'))
            for idx, img in enumerate(img_list):  # 用循环遍历上面的照片路径
                image = PIL.Image.open(img)  # 打开照片
                # 如果是横着的，就先旋正 ---- os.path.basename(img)) --> 仅有图片名称（后缀）
                if re.match('heng', os.path.basename(img)):  # 如果是以‘heng’开头，那就为True
                    # print("现在是横的", img.split(os.sep)[-1])
                    image = image.rotate(-90, expand=True)
                elif re.match('dao', os.path.basename(img)):
                    # print("现在是完全倒的")
                    image = image.rotate(180, expand=True)
                image_path = os.path.join(self.route, Before_Treatment, os.path.basename(img))
                image.save(image_path)  # 保存照片。前面是文件夹名，后面是分割出来的照片名称（还是原本的名称）
                # os.sep：路径分割符号，如\  img.split()：遇到括号里的就分割
            # print("所有图片已全部旋正")

        # 学号裁剪
        def cropping_fraction(self, my_image, out_iamge_frame, with_frame_wide_drop,
                              with_frame_wide, with_frame_tall_drop, with_frame_tall):
            # route ---- 裁剪目录，my_image ---- 图片路径
            # out_iamge_frame ---- 裁剪后存放图片
            num = 'xue_hao'
            # 读取照片读取到的是BGR形式
            image1 = cv2.imread(my_image)
            # 将BGR转化成BGR色彩格式的照片,裁剪需要将他转化为RGB
            image1 = cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)
            new_image = image1.copy()  # 复制图片
            count = 1
            for i in range(with_frame_wide_drop, with_frame_wide_drop + with_frame_wide + 1, with_frame_wide):
                new_image2 = new_image[with_frame_tall_drop:with_frame_tall_drop + with_frame_tall,
                             i:i + with_frame_wide, :]
                # 生成保存图片路径（包含名称）
                serial_number = os.path.basename(my_image).split('_')[2].split('.')[0]
                output_file1 = os.path.join(self.route, out_iamge_frame, f"{serial_number}_{num}_{count}.jpg")
                # 将RGB转换回BGR
                new_image_bgr = cv2.cvtColor(new_image2, cv2.COLOR_RGB2BGR)
                # 将图片保存到目录
                cv2.imwrite(output_file1, new_image_bgr)
                count += 1

        # 裁剪调用
        def start_cropping(self):
            global scan_dir
            # 1、------------------ 对扫描出来的图片进行旋正 -----------------------
            # scan_route = 'E:/xia_zai/sao_miao/shi_juan'  # 扫描出来图片位置
            Before_Treatment = 'Before_Treatment'  # 旋正后图片位置
            self.rotate(scan_route=scan_dir, Before_Treatment=Before_Treatment)
            # 2、 --------------------------- 裁剪学号 ------------------------
            Before_Treatment = 'Before_Treatment'  # 旋正后图片位置
            self.input_cropping = 'cropping'  # 裁剪后的图片位置(传裁剪之后的文件夹名给预处理)
            img_list = glob.glob(os.path.join(self.route, Before_Treatment, '*jpg'))  # 读取裁剪出来的图片
            # 创建裁剪后的图片位置文件，有了的话就删掉原来的
            mkdir_train(route=self.route, path=self.input_cropping)
            # 循环遍历图片，一张一张裁剪
            for my_image in img_list:
                # 学号裁剪
                self.cropping_fraction(my_image=my_image, out_iamge_frame=self.input_cropping,
                                  with_frame_wide_drop=2429,
                                  with_frame_wide=274, with_frame_tall_drop=469, with_frame_tall=277)

    # 预处理类
    class Student_pretreatment:

        def __init__(self, route, input_cropping):
            self.route = route  # 学号识别文件夹
            self.input_cropping = input_cropping  # 接收裁剪出来的文件夹名称
            self.start_pretreatment()
        # ************************* 预处理函数定义 ********************************

        # 定义像素翻转函数
        class InvertColor:
            def __call__(self, tensor):
                return 1 - tensor  # 对像素值进行反转

        # 二值化处理
        def binarzation(self, img, th=80):
            img = np.array(img)  # 转化为NumPy数组
            bin = np.copy(img)
            bin[img >= th] = 255  # 使用255表示白色
            bin[img < th] = 0  # 使用0表示黑色
            return PIL.Image.fromarray(bin)  # 将numpy数组转换回PIL图像

        # 像素翻转、二值化等
        def pretreatment(self, output_dir):
            # 如果输出目录不存在，则创建
            mkdir_train(route=self.route, path=output_dir)
            # 定义图像预处理操作
            preprocess = transforms.Compose([
                transforms.Resize((128, 128)),  # 缩放
                transforms.Grayscale(num_output_channels=1),  # 将图像转换为灰度图
                transforms.ToTensor(),  # 转Tensor
                self.InvertColor()  # 像素翻转
            ])

            # 遍历输入目录中的所有图像文件并进行预处理
            # for folders in glob.glob(os.path.join(route, input_dir, '*/')):  # 遍历文件夹
            #
            #     # 为每张试卷创建预处理好的文件夹（和原本名字一样）
            #     path = os.path.basename(os.path.normpath(folders))  # 提出文件夹名称
            #     mkdir_train(route=home_dir, path=os.path.join(output_dir, path))  # 创建文件夹
            image_list = glob.glob(os.path.join(self.route, self.input_cropping, '*.jpg'))
            for image_path in image_list:
                # 打开图像
                image = PIL.Image.open(image_path)

                # 调用transforms函数
                preprocessed_image = preprocess(image)

                # 将Tensor转回PIL图像以便保存
                transformed_image = transforms.ToPILImage()(preprocessed_image)

                # 对图像进行二值化处理
                transformed_image = self.binarzation(transformed_image)
                # 连接保存路径，后面那个是从路径中抽取文件名，确保保存的图片和原来的一致
                output_path = os.path.join(self.route, output_dir, os.path.basename(image_path))
                # 保存图片
                transformed_image.save(output_path)

        # 二次裁剪函数
        def singulation(self, input_dir, out_dir, test):  # out_dir，存放图片的类文件夹
            # 在当前目录创建存放输出的文件夹
            mkdir_train(route=self.route, path=out_dir)
            if not os.path.exists(os.path.join(self.route, out_dir, test)):
                os.makedirs(os.path.join(self.route, out_dir, test))
            # 遍历预处理后的图像，进行裁剪
            image_list = glob.glob(os.path.join(self.route, input_dir, '*.jpg'))
            for image_path in image_list:
                # 读取输入图片
                image = cv2.imread(image_path)
                # 转换成灰度图
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                # 二值化处理,ret是阈值，binary是图像
                ret, binary = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY)



                # contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)

                result = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
                if len(result) == 3:  # OpenCV 3.x
                    _img, contours, hierarchy = result
                else:  # OpenCV 4.x/5.x
                    contours, hierarchy = result

                contours = sorted(contours, key=lambda i: cv2.contourArea(i), reverse=True)  # 这里根据面积去划分轮廓大小，然后去第二个裁剪即可（里面的那一层框）
                x, y, w, h = cv2.boundingRect(contours[1])
                # 将图像转化为RGB用于裁剪，伪RGB，因为本来是单通道的
                # image1 = cv2.cvtColor(binary, cv2.COLOR_BGR2RGB)
                # new_image = image1[y + 2:y + h - 3, x + 2:x + w - 3, :]  # ‘找点’文档下面有说明
                new_image = binary[y + 2:y + h - 3, x + 2:x + w - 3]  # 仍是单通道
                # 对裁剪后的图片进行保存
                out_put_file = os.path.join(self.route, out_dir, test, os.path.basename(image_path))
                # new_image_bgr = cv2.cvtColor(new_image, cv2.COLOR_RGB2BGR)

                cv2.imwrite(out_put_file, new_image)

        # 预处理调用：
        def start_pretreatment(self):
            # 1、---------------- 对裁剪出来的图片做像素翻转 --------------- out_image_test  out_image_frame
            # input_dir = 'cropping'  # 需要预处理的图片所在文件夹路径
            output_dir = 'pretreatment'  # 预处理后的图片所在文件夹路径
            # 调用像素翻转函数
            self.pretreatment(output_dir)
            # 注意：在这里即使转换成了灰度图，加载数据前的预处理时仍是需要再次转成灰度图

            # 2、-------------- 对像素翻转后的图片进行二次裁剪（裁掉框） -----------------
            final_input_dir = 'pretreatment'  # 像素翻转后的文件夹名
            self.input_pretreatment = 'final_test'  # 裁剪后的文件夹名(将预处理出来的文件夹传给预测)
            test = 'test'
            # 二次裁剪函数
            self.singulation(final_input_dir, self.input_pretreatment, test)

            print()
            # print('图片预处理完毕')

    # 预测类
    class Student_prediction:

        def __init__(self, route, input_pretreatment, madel_path):
            self.route = route  # 学号识别文件夹
            self.input_pretreatment = input_pretreatment  # 预处理出来的文件夹名称
            self.madel_path = madel_path  # 模型权重位置
            self.start_prediction()

        # 3、*************************** 模型预测 ***********************************************
        # 加载图片函数：自定义一个排序函数，使数据集按照文件名排序加载
        def make_sorted_dataset(self, img_dir, transform):
            dataset = datasets.ImageFolder(img_dir, transform=transform)
            dataset.samples = sorted(dataset.samples,
                                     key=lambda x: int(re.search(r'\d+', os.path.basename(x[0])).group()))
            return dataset

        # 模型预测函数
        def test_model(self, model, device, test_loader, dataset):
            # ---------------------- 整体思路：----------------------
            #   （1）存储路径：
            #       将所有图片路径存储起来，接着一张试卷一张试卷送进去（43张图片），然后得到预测标签
            #   （2）将标签对应路径：
            #       将这些结果左到右一个个抽出来对上路径，以字典格式
            # 直接开始模型验证（禁用Dropout、Batch Normalization参数与训练模型不同）
            model.eval()
            count = 0
            # 存储每张试卷的结果，然后嵌套在列表中
            result_dict = {}

            # 思路：每张试卷存一个字典，然后将字典嵌套在列表中，再遍历列表，批改每张试卷
            with torch.no_grad():  # 不会计算梯度， 也不会进行反向传播
                for i, (data, target) in enumerate(test_loader):  # 提取照片和标签
                    # 获取final_test文件夹下所有图片图片路径
                    #   dataset.samples ---- 所有图片的路径及对应标签[（图片路径，标签）,……]
                    #   paths ---- 存储每个图片对应的绝对路径
                    paths = [dataset.samples[idx][0] for idx in
                             range(len(dataset.samples))]

                    # 将图片和标签都部署到device上
                    data, target = data.to(device), target.to(device)
                    # 将测试数据传播神经网络，返回测试结果
                    output = model(data)
                    # 找到每张照片概率值最大的下标
                    pred = output.max(1, keepdim=True)[1]  # output.max（）返回的的是 [最大概率值，标签]
                    data = data.cpu().numpy()
                    # 因为pred是通过GPU计算得到的，因此也要放到cpu上来
                    pred = pred.cpu().numpy()

                    # fig, axes = plt.subplots(1, len(data), figsize=(20, 5))

                    for i in range(len(data)):
                        # 将（通道，高，宽）转化为（高，宽，通道）
                        image = data[i].transpose((1, 2, 0))
                        # 对照片进行归一化（0-1）
                        # image = (image - image.min()) / (image.max() - image.min())
                        prediction = pred[i][0]
                        # 根据整数预测结果，返回真实标签
                        # 将文件名对应文件预测标签以字典格式存储起来
                        #       os.path.basename() ---- 从绝对路径中抽取文件名称， paths[count] ---- 绝对路径
                        result_dict[os.path.basename(paths[count])] = prediction
                        count += 1
                        # 这个是将每张试卷的结果嵌套在同一个列表里面

                        # 显示图片
                        # ax = axes[i]
                        # ax.imshow(image)
                        # ax.set_title(f'{prediction}')
                        # ax.axis('off')
                        # plt.show()
            return result_dict

        def start_prediction(self):
            # 1、定义超参数
            BATCH_SIZE = 43
            DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")  # 训练数据集的轮次
            classes_num = 16  # 数据集的类别数

            # 2、构建transforms， 对图像做处理
            transform = transforms.Compose([
                transforms.Resize((64, 64)),
                transforms.Grayscale(num_output_channels=3),  # 将图像转换为灰度图
                transforms.ToTensor(),  # 将图片转换成tensor
                transforms.Normalize((0.1307,), (0.3081,))  # 正则化：降低模型复杂度，防止过拟合
            ])

            # 3、数据加载
            test_set = self.make_sorted_dataset(img_dir=os.path.join(self.route, self.input_pretreatment), transform=transform)
            test_loader = DataLoader(test_set, batch_size=BATCH_SIZE, shuffle=False)

            # 4、加载模型
            model = models.resnet50(pretrained=False)
            model.to(DEVICE)
            # 修改全连接
            num_ftrs = model.fc.in_features  # 获取第二层全连接输入的神经元数量
            model.fc = nn.Linear(num_ftrs, classes_num).to(DEVICE)

            # 5、加载checkpoint并修改全连接
            checkpoint = torch.load(self.madel_path)
            model.load_state_dict(checkpoint)
            result_dict = self.test_model(model, DEVICE, test_loader, dataset=test_set)  # 调用预测函数

            self.test_idx = {}  # 定义学号识别总结果

            # {'1_xue_hao_1.jpg': 1, '1_xue_hao_2.jpg': 6,
            # '2_xue_hao_1.jpg': 2, '2_xue_hao_2.jpg': 5, '3_xue_hao_1.jpg': 3, '3_xue_hao_2.jpg': 9}

            # 连接学号
            for filename, prediction in result_dict.items():
                parts = filename.split('_')
                idx = parts[0]  # 获取试卷序号
                distinguish = parts[3].split('.')[0]  # 获取图片对应的序号
                first_digit = int(prediction)  # 将标签转为数字
                if distinguish == '1':
                    second_filename = f'{parts[0]}_xue_hao_2.jpg'  # 查找对应的序号2的标签
                    second_digit = int(result_dict.get(second_filename, 'error'))  # 返回序号2的标签
                    sum = first_digit * 10 + second_digit
                else:
                    continue
                self.test_idx[filename] = sum

    def start(self):
        # 1、************** 裁剪 *****************
        if not os.path.exists(self.route):
            os.makedirs(self.route)
        cropping_student = self.Cropping_student(self.route)

        # 2、************* 预处理 ****************
        student_pretreatment = self.Student_pretreatment(self.route, cropping_student.input_cropping)

        # 3、************* 预测 *****************
        student_prediction = self.Student_prediction(route=self.route, input_pretreatment=student_pretreatment.input_pretreatment,
                                                     madel_path=self.madel_path)

        self.test_idx = student_prediction.test_idx  # 学号识别的结果

        print()
        print(f"2、********************  学号识别成功  ********************\n结果 ---- {self.test_idx}")


# 试卷的裁剪
# ------------------ 实现功能：对扫描出来的所有试卷进行裁剪工作 --------------------------------
class Cropping_test():

    # 重新声明一下全局变量，避免警告
    global select_number
    global determine_number
    global subjectivity_number

    def __init__(self, route, test_dict):
        self.route = route  # 试卷识别总目录
        self.test_dict = test_dict  # 学号识别出来的结果
        self.start()

    # 图片旋正函数
    #   裁剪之前的照片（扫描处理之后） ----- Before_Treatment = 'Before_Treatment'
    #   存放裁剪出来的照片文件夹名称 ---- out_iamge_frame = 'out_image_test'
    def rotate(self, scan_route, Before_Treatment):
        # -------------------------  对扫描出来的图片进行转正  -------------------------------
        # 创建存放旋正后图片文件夹：
        mkdir_train(route=self.route, path=Before_Treatment)
        # 读取image文件夹下的所有jpg照片路径
        img_list = glob.glob(os.path.join(scan_route, '*jpg'))
        for idx, img in enumerate(img_list):  # 用循环遍历上面的照片路径
            image = PIL.Image.open(img)  # 打开照片
            # 如果是横着的，就先旋正 ---- os.path.basename(img)) --> 仅有图片名称（后缀）
            if re.match('heng', os.path.basename(img)):  # 如果是以‘heng’开头，那就为True
                # print("现在是横的", img.split(os.sep)[-1])
                image = image.rotate(-90, expand=True)
            elif re.match('dao', os.path.basename(img)):
                # print("现在是完全倒的")
                image = image.rotate(180, expand=True)
            image_path = os.path.join(self.route, Before_Treatment, os.path.basename(img))
            image.save(image_path)  # 保存照片。前面是文件夹名，后面是分割出来的照片名称（还是原本的名称）
            # os.sep：路径分割符号，如\  img.split()：遇到括号里的就分割
        # print("所有图片已全部旋正")

    # 分数栏裁剪函数
    def cropping_fraction(self, out_iamge_frame, fraction_wide_drop, fraction_wide,
                          num_interval, fraction_tall, fraction_tall_drop, serial_number, fraction_row_digit):
        # 读取照片读取到的是BGR形式
        image1 = cv2.imread(self.my_image)
        # 将BGR转化成BGR色彩格式的照片,裁剪需要将他转化为RGB
        image1 = cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)
        new_image = image1.copy()  # 复制图片
        # 用于区分题号
        num = select_number + determine_number + 1
        # 用于区分同一题号的框
        count = 1
        for i in range(fraction_row_digit):
            # 用两层循环，第一层是跳两个框和数字（740），第二层就直接裁剪两个框就行（264）
            for i in range(fraction_wide_drop, fraction_wide_drop + fraction_wide * 8 + num_interval * 3,
                           fraction_wide * 2 + num_interval):
                for arrange_drop in range(i, i + fraction_wide * 2, fraction_wide):
                    # 根据像素坐标裁剪 ------------ 注：这里的切片是到右边那个数的（行不变，裁列）
                    new_image2 = new_image[fraction_tall_drop:fraction_tall_drop + fraction_tall,
                                               arrange_drop:arrange_drop + fraction_wide, :]
                    # 生成保存图片路径（包含名称）
                    output_file1 = os.path.join(self.route, out_iamge_frame, serial_number, f"{serial_number}_{num}_{count}.jpg")
                    # 将RGB转换回BGR
                    new_image_bgr = cv2.cvtColor(new_image2, cv2.COLOR_RGB2BGR)
                    # 将图片保存到目录
                    cv2.imwrite(output_file1, new_image_bgr)
                    # 区分同一个题的两个框
                    count += 1
                    if count == 3:
                        count = 1
                # 区分题号
                num += 1
            fraction_tall_drop += fraction_tall
        return fraction_tall_drop

    # 选择题裁剪函数
    def cropping_select(self, out_iamge_frame, select_wide_drop,
                 select_wide, num_interval, select_tall, select_tall_drop, serial_number, select_row_digit):
        # print(f"--------------- 正在裁剪剪第{idx+1}张 ---------------")
        # 读取照片
        image1 = cv2.imread(self.my_image)
        # 将BGR转化成BGR色彩格式的照片
        image1 = cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)
        new_image = image1.copy()  # 复制图片
        # 区分后缀
        count = 1
        for j in range(select_row_digit):
            name = "xuan_ze"
            # 迭代每一列列(range中从第二个格子开始)  注：第二个数是最后一列，要加1才行
            for arrange_wide in range(select_wide_drop, select_wide_drop+select_wide*6
                                      + num_interval * 5, select_wide + num_interval):
                # 根据像素坐标裁剪 ------------ 注：这里的切片是到右边那个数的（行不变，裁列）
                new_image2 = new_image[select_tall_drop:select_tall_drop + select_tall,
                            arrange_wide:arrange_wide + select_wide, :]
                # 生成保存图片路径（包含名称）
                output_file1 = os.path.join(self.route, out_iamge_frame, serial_number, f"{serial_number}_{name}_{count}.jpg")
                # 将RGB转换回BGR
                new_image_bgr = cv2.cvtColor(new_image2, cv2.COLOR_RGB2BGR)
                # 将图片保存到目录
                cv2.imwrite(output_file1, new_image_bgr)
                # 改后缀
                count += 1
            select_tall_drop += select_tall
        return select_tall_drop

    # 判断题裁剪函数
    def cropping_determine(self, out_iamge_frame, determine_wide_drop, determine_wide,
                           num_interval, determine_tall, determine_tall_drop, serial_number, determine_row_digit):
        # print(f"--------------- 正在裁剪剪第{idx+1}张 ---------------")
        # 读取照片
        image1 = cv2.imread(self.my_image)
        # 将BGR转化成BGR色彩格式的照片
        image1 = cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)
        new_image = image1.copy()  # 复制图片
        # 区分后缀
        count = 1
        for j in range(determine_row_digit):
            name = "pan_duan"
            # 迭代每一列列(range中从第二个格子开始)  注：第二个数是最后一列，要加1才行
            for arrange_wide in range(determine_wide_drop, determine_wide_drop+determine_wide * 6
                                      + num_interval * 5, determine_wide + num_interval):
                # 根据像素坐标裁剪 ------------ 注：这里的切片是到右边那个数的（行不变，裁列）
                new_image2 = new_image[determine_tall_drop:determine_tall_drop + determine_tall,
                            arrange_wide:arrange_wide + determine_wide, :]
                # 生成保存图片路径（包含名称）
                output_file1 = os.path.join(self.route, out_iamge_frame, serial_number, f"{serial_number}_{name}_{count+select_number}.jpg")  # 加上选择题的数量
                # 将RGB转换回BGR
                new_image_bgr = cv2.cvtColor(new_image2, cv2.COLOR_RGB2BGR)
                # 将图片保存到目录
                cv2.imwrite(output_file1, new_image_bgr)
                # 改后缀
                count += 1
            determine_tall_drop += determine_tall
        # 这里是每裁剪一个就题号就会加一，而且

    def start(self):
        # 1、---------------- 先创建个总目录文件夹 ---------------------------
        # 在裁剪下面创建一个文件夹，免得太乱
        if not os.path.exists(self.route):
            os.makedirs(self.route)
        # 2、------------------ 对扫描出来的图片进行旋正 -----------------------
        scan_route = 'E:/xia_zai/sao_miao/shi_juan'  # 扫描出来图片位置
        Before_Treatment = 'Before_Treatment_test'  # 旋正后图片位置
        self.rotate(scan_route, Before_Treatment)

        # 3、 --------------------------- 分别对图片的分数栏、选择题、判断题进行裁剪 ------------------------
        Before_Treatment = 'Before_Treatment_test'  # 旋正后图片位置
        self.input_cropping = 'cropping_test'  # 裁剪后的图片位置  # 需要对这个文件名进行返回

        img_list = glob.glob(os.path.join(self.route, Before_Treatment, '*jpg'))
        # 创建裁剪后的图片位置文件，有了的话就删掉原来的
        mkdir_train(route=self.route, path=self.input_cropping)
        # 循环遍历图片，一张一张裁剪
        for my_image in img_list:
            self.my_image = my_image  # 在这定义就不用每次调用都传

            # 获取‘zheng_test_1.jpg’中的后面的序号，然后拼接‘xue_hao’图片的命名查找对应真实学号
            serial_number = str(self.test_dict.get(os.path.basename(self.my_image).split('_')[2].split('.')[0] + '_xue_hao_1.jpg', 'error'))

            # 为每张试卷都创建一个单独的文件夹，将同一张试卷的分数栏、选择题、判断题都放到那个文件夹里面。serial_number 就是区分每张试卷的单独文件夹
            if not os.path.exists(os.path.join(self.route, self.input_cropping, serial_number)):
                os.makedirs(os.path.join(self.route, self.input_cropping, serial_number))

            # 裁剪分数栏,返回分数栏的裁剪后的高起点
            fraction_tall_drop = self.cropping_fraction(self.input_cropping, fraction_wide_drop=368, fraction_wide=274, num_interval=192,
                                                        fraction_tall=282, fraction_tall_drop=910, serial_number=serial_number,
                                                        fraction_row_digit=math.ceil(subjectivity_number/4))  # 传入的是题目数量，将题目数量除于列数即为行数
            # 裁剪选择题， 返回选择题裁剪后的高起点
            select_tall_drop = self.cropping_select(self.input_cropping, select_wide_drop=396, select_wide=294, num_interval=170,
                                                    select_tall=282, select_tall_drop=fraction_tall_drop + 311,
                                                    serial_number=serial_number, select_row_digit=math.ceil(select_number/6))
            # 裁剪判断题
            self.cropping_determine(self.input_cropping, determine_wide_drop=396, determine_wide=294, num_interval=170,
                                    determine_tall=282, determine_tall_drop=select_tall_drop + 311,
                                    serial_number=serial_number, determine_row_digit=math.ceil(determine_number/6))
            # 参数说明：
            #   out_iamge_frame ---- 输出目录
            #   serial_number ---- 试卷序号
            #   fraction_row_digit ---- 框内有多少行
            #   num_interval ---- 数字间隔
        print()
        print("3、********************  所有图片裁剪成功  ********************")


# 进行试卷的图片的预处理
# ------------------ 实现功能：对试卷中的图像进行预处理（缩放、转灰度、像素翻转）后保存 ----------------------------
class Img_pretreatment_test():
    def __init__(self, route, input_cropping):
        self.input_cropping = input_cropping  # 接收裁剪之后文件夹名称
        self.route = route
        self.start()

    # 定义像素翻转函数
    class InvertColor:
        def __call__(self, tensor):
            return 1 - tensor  # 对像素值进行反转

    # 二值化处理
    def binarzation(self, img, th=80):
        img = np.array(img)  # 转化为NumPy数组
        bin = np.copy(img)
        bin[img >= th] = 255  # 使用255表示白色
        bin[img < th] = 0  # 使用0表示黑色
        # 判断图片里面是否是没有框、数字。看他255像素是否大于900
        if len(bin[img > th]) < 900:
            return 0
        else:
            return PIL.Image.fromarray(bin)  # 将numpy数组转换回PIL图像

    # 图像预处理
    def pretreatment(self, output_dir):
        # 如果输出目录不存在，则创建
        mkdir_train(route=self.route, path=output_dir)
        # 定义图像预处理操作
        preprocess = transforms.Compose([
            transforms.Resize((128, 128)),  # 缩放
            transforms.Grayscale(num_output_channels=1),  # 将图像转换为灰度图
            transforms.ToTensor(),  # 转Tensor
            self.InvertColor()  # 像素翻转
        ])

        # 遍历输入目录中的所有图像文件并进行预处理
        for folders in glob.glob(os.path.join(self.route, self.input_cropping, '*/')):  # 遍历文件夹

            # 为每张试卷创建预处理好的文件夹（和原本名字一样）
            path = os.path.basename(os.path.normpath(folders))  # 提出文件夹名称
            mkdir_train(route=self.route, path=os.path.join(output_dir, path))  # 创建文件夹

            for filename in os.listdir(folders):  # 遍历每个文件夹里面的图片
                # 连接读取进来图片路径
                image_path = os.path.join(folders, filename)
                # 打开图像
                image = PIL.Image.open(image_path)

                # 调用transforms函数
                preprocessed_image = preprocess(image)

                # 将Tensor转回PIL图像以便保存
                transformed_image = transforms.ToPILImage()(preprocessed_image)

                # 对图像进行二值化处理
                transformed_image = self.binarzation(transformed_image)
                if transformed_image == 0:  # 返回0表示图片里面没有框，数字
                    continue
                # 连接保存图片路径
                output_path = os.path.join(self.route, output_dir, path, filename)
                # 保存图片
                transformed_image.save(output_path)

    # 二次裁剪函数
    def singulation(self, input_dir, out_dir):
        # 在当前目录创建存放输出的文件夹
        mkdir_train(route=self.route, path=out_dir)
        # 遍历预处理后的图像，进行裁剪
        for folders in glob.glob(os.path.join(self.route, input_dir,  '*/')):  # 遍历文件夹
            # 为每张试卷创建预处理好的文件夹（和原本名字一样）
            path = os.path.basename(os.path.normpath(folders))  # 提出文件夹名称
            mkdir_train(route=self.route, path=os.path.join(out_dir, path))  # 创建文件夹
            for filename in os.listdir(folders):  # 遍历每个文件夹里面的图片
                # 读取输入图片
                image = cv2.imread(os.path.join(folders, filename))
                # 转换成灰度图
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                # 二值化处理,ret是阈值，binary是图像
                ret, binary = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY)
                # 框出所有轮廓。
                #   cv2.RETR_EXTERNAL ---- 只检测外部轮廓，而不会检测嵌套在里面的轮廓。并且，检测的还是轮廓的最外围。里面那一圈也不会检测。比如一个正方框框着一个0，就进检测到外面那个正方框外围，而不会检测到里面0的轮廓
                #   cv2.CHAIN_APPROX_NONE ---- 保存每个轮廓的所有坐标点
                #   返回的countours ---- 是一个三维列表，每个轮廓的x，y坐标作为一个二维列表。[[x，y]]


                # contours, hierarchy = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)

                result = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
                if len(result) == 3:  # OpenCV 3.x
                    _img, contours, hierarchy = result
                else:  # OpenCV 4.x/5.x
                    contours, hierarchy = result

                # 根据轮廓的长度对轮廓进行排序
                #   sorted（） ---- 排序函数
                #   contours ---- 排序对象
                #   key ----
                #   reverse ---- 表示从长到短排序
                contours = sorted(contours, key=lambda i: cv2.contourArea(i), reverse=True)  # 这里根据面积去划分轮廓大小，然后去第二个裁剪即可（里面的那一层框）
                # print(f'{filename} ---- {len(contours)}')
                # 返回里面那一层轮廓的坐标(x,y) ---- 轮廓的左上角点（最外）， w，h分别是轮廓的宽和高
                x, y, w, h = cv2.boundingRect(contours[1])
                # 将图像转化为RGB用于裁剪，伪RGB，因为本来是单通道的
                # image1 = cv2.cvtColor(binary, cv2.COLOR_BGR2RGB)
                # new_image = image1[y + 2:y + h - 3, x + 2:x + w - 3, :]  # ‘找点’文档下面有说明
                new_image = binary[y + 2:y + h - 3, x + 2:x + w - 3]  # 仍是单通道
                # 对裁剪后的图片进行保存
                out_put_file = os.path.join(self.route, out_dir, path, filename)
                # new_image_bgr = cv2.cvtColor(new_image, cv2.COLOR_RGB2BGR)
                cv2.imwrite(out_put_file, new_image)
        print()
        print("4、********************  所有图片的框去除完毕成功  ********************")

    def start(self):

        # 1、---------------- 对裁剪出来的图片做像素翻转 --------------- out_image_test  out_image_frame
        output_dir = 'img_pretreatment_test'  # 预处理后的图片所在文件夹路径
        # 调用像素翻转函数
        self.pretreatment(output_dir)
        # 注意：在这里即使转换成了灰度图，加载数据前的预处理时仍是需要再次转成灰度图

        # 2、--------------  对像素翻转后的图片进行二次裁剪（裁掉框）  -----------------
        self.input_pretreatment = 'final_test'  # 裁剪后的文件夹名  (需要返回：对最后处理出来的图片文件夹进行返回，返回给预测函数)
        # 二次裁剪函数
        self.singulation(output_dir, self.input_pretreatment)


class Overall_forecast:

    # 重新声明一下，避免警告
    global select_number
    global determine_number
    global subjectivity_number

    global select_answer
    global determine_answer

    def __init__(self, model_path, test_data_path, select_score, determine_score):
        self.model_path = model_path  # 模型路径
        self.test_data_path = test_data_path  # 测试集路径
        self.select_score = select_score  # 选择题每题分数
        self.determine_score = determine_score  # 判断题每题分数
        self.start()

    # 加载图片函数：自定义一个排序函数，使数据集按照文件名排序加载
    def make_sorted_dataset(self, img_dir, transform):
        dataset = datasets.ImageFolder(img_dir, transform=transform)
        dataset.samples = sorted(dataset.samples, key=lambda x: int(re.search(r'\d+', os.path.basename(x[0])).group()))
        return dataset

    # 送进模型预测函数（# 将batch_size和真实标签字典传进来）
    def test_model(self, model, device, test_loader, dataset, batch_size, real_label):
        # ---------------------- 整体思路：----------------------
        #   （1）存储路径：
        #       将所有图片路径存储起来，接着一张试卷一张试卷送进去（43张图片），然后得到预测标签
        #   （2）将标签对应路径：
        #       将这些结果左到右一个个抽出来对上路径，以字典格式
        # 直接开始模型验证（禁用Dropout、Batch Normalization参数与训练模型不同）
        model.eval()
        count = 0

        # 存储每张试卷的结果，然后嵌套在列表中
        result_list = []
        result_dict = {}

        # 思路：这个返回的是每一张图片的预测结果
        with torch.no_grad():  # 不会计算梯度， 也不会进行反向传播
            for i, (data, target) in enumerate(test_loader):  # 提取照片和标签
                # 获取final_test文件夹下所有图片图片路径
                #   dataset.samples ---- 所有图片的路径及对应标签[（图片路径，标签）,……]
                #   paths ---- 存储每个图片对应的绝对路径
                paths = [dataset.samples[idx][0] for idx in
                         range(len(dataset.samples))]
                # 将图片和标签都部署到device上
                data = data.to(device)
                # 将测试数据传播神经网络，返回测试结果
                output = model(data)
                # 找到每张照片概率值最大的下标
                pred = output.max(1, keepdim=True)[1]  # output.max（）返回的的是 [最大概率值，标签]
                data = data.cpu().numpy()
                # 因为pred是通过GPU计算得到的，因此也要放到cpu上来
                pred = pred.cpu().numpy()

                # fig, axes = plt.subplots(1, len(data), figsize=(20, 5))

                # 根据将图片名称与预测真实标签相对应
                for i in range(len(data)):
                    # 将（通道，高，宽）转化为（高，宽，通道）
                    # image = data[i].transpose((1, 2, 0))
                    # 对照片进行归一化（0-1）
                    # image = (image - image.min()) / (image.max() - image.min())

                    # 根据整数预测结果，返回真实标签
                    prediction = real_label.get(str(pred[i][0]), 'error')
                    # 将文件名对应文件预测标签以字典格式存储起来
                    #       os.path.basename() ---- 从绝对路径中抽取文件名称， paths[count] ---- 绝对路径
                    result_dict[os.path.basename(paths[count])] = prediction
                    count += 1
                    # 这个是将每张试卷的结果嵌套在同一个列表里面
                    if len(result_dict) == batch_size:
                        result_list.append(result_dict)
                        result_dict = {}
                    # 显示图片
                    # ax = axes[i]
                    # ax.imshow(image)
                    # ax.set_title(f'{prediction}')
                    # ax.axis('off')
                    # plt.show()
            # ************** 下面是打印每个照片对应的结果，并且将结果进行简化，所有试卷就分了选择题和判断题，转为 题号：对应答案。不过字典前面有试卷序号  ***********************
            print()
            print("下面是每张试卷的所有图片返回结果，一个字典为一张试卷")
            pan_duan_list = []
            xuan_ze_list = []
            pan_duan_dict = {}
            xuan_ze_dict = {}

            for i in result_list:
                print(i)

                serial_number = list(i.keys())[0].split('_')[0]  # 分出试卷的序号，根据第一张图片的名字来拆的
                for idx in range(max(select_number, determine_number)):  # 这个是选择/判断的总题号
                    idx += 1
                    # 如果是判断题数量多：就跟选择题数量一起获取答案，超出选择题数量的仅让判断题获取答案
                    if select_number < determine_number:
                        if idx <= select_number:
                            xuan_ze = i.get(f'{serial_number}_xuan_ze_{idx}.jpg', '-')  # 根据题号获取对应答案
                            xuan_ze_dict[idx] = xuan_ze  # 存进字典中，题号就是他的键，答案是值
                            pan_duan = i.get(f'{serial_number}_pan_duan_{idx+select_number}.jpg', '-')
                            pan_duan_dict[idx + select_number] = pan_duan  # 加24是为了对应上试卷上的判断题题号
                        else:
                            pan_duan = i.get(f'{serial_number}_pan_duan_{idx+select_number}.jpg', '-')
                            pan_duan_dict[idx + 24] = pan_duan
                    # 如果是选择题数量多：就跟判断题一起获取答案，超出判断题数量的仅让选择题获取
                    else:
                        if idx <= determine_number:
                            xuan_ze = i.get(f'{serial_number}_xuan_ze_{idx}.jpg', '-')  # 根据题号获取对应答案
                            xuan_ze_dict[idx] = xuan_ze  # 存进字典中，题号就是他的键，答案是值
                            pan_duan = i.get(f'{serial_number}_pan_duan_{idx+select_number}.jpg', '-')
                            pan_duan_dict[idx + select_number] = pan_duan  # 加24是为了对应上试卷上的判断题题号
                        else:
                            xuan_ze = i.get(f'{serial_number}_xuan_ze_{idx}.jpg', '-')
                            xuan_ze_dict[idx] = xuan_ze
                # 分别将每张试卷的选择题结果和判断题结果加到列表里面去
                pan_duan_list.append({
                    f'{serial_number}': f'{pan_duan_dict}'
                })
                xuan_ze_list.append({
                    f'{serial_number}': f'{xuan_ze_dict}'
                })
                print()

            print('下面是每张试卷的题号对应答案：')
            for i in xuan_ze_list:
                print('选择题答案 ---- ', i)
            for i in pan_duan_list:
                print('判断题答案 ---- ', i)

        return result_list

    # 改题函数（逻辑：# 遍历照片对应标签的字典，根据文件名从答案的字典中找出答案，并与预测结果想比对）
    def determine(self, resul_list):
        final_reslt = []  # 装每张试卷的选择题和判断题正确个数
        column_dict = {}  # 装每张试卷的每到大题标签
        # 定义整个班的答题情况
        select_correct_dict = {}
        determine_correct_dict = {}
        for resul_dict in resul_list:
            # 定义题型正确或者正确的变量
            xuan_ze_correct = 0
            pan_duan_correct = 0
            # 遍历每张答题卡
            for filename, prediction in resul_dict.items():
                # 在这里将试卷的序号提出来，给下面保存使用。就随便提一个照片的路径即可
                test_number = filename.split('_')[0]
                if 'xuan_ze' in filename:
                    # 提取选择题题号
                    number_select = filename.split('_')[3].split('.')[0]
                    # 根据序号，从正确答案的字典中找出对应的正确答案
                    answer = select_answer.get(f'xuan_ze_{number_select}')
                    # 判断正确答案answer是否和预测的答案prediction相同
                    if prediction == answer:
                        xuan_ze_correct += 1

                        # 统计班每道题的正确数量
                        if number_select in select_correct_dict:
                            select_correct_dict[number_select] += 1
                        else:
                            select_correct_dict[number_select] = 1

                    else:
                        # 如果错误的题号没在正确已有题号中那就让他等于0（因为可以都错了）
                        if number_select not in select_correct_dict:
                            select_correct_dict[number_select] = 0

                elif 'pan_duan' in filename:
                    number_determine = filename.split('_')[3].split('.')[0]
                    answer = determine_answer.get(f'pan_duan_{number_determine}')
                    if prediction == answer:
                        pan_duan_correct += 1

                        # 统计班每道题的正确数量
                        if number_determine in determine_correct_dict:
                            determine_correct_dict[number_determine] += 1
                        else:
                            determine_correct_dict[number_determine] = 1

                    else:
                        # 如果错误的题号没在正确已有题号中那就让他等于0（因为可以都错了）
                        if number_determine not in determine_correct_dict:
                            determine_correct_dict[number_determine] = 0

                # 不是选择不是判断就放一边
                else:
                    column_dict[filename] = prediction

            # 将每张试卷的结果统计成字典，嵌套到列表中
            final_reslt.append({
                f'shi_juan_{test_number}': {'xuan_ze_correct': xuan_ze_correct,
                                        'pan_duan_correct': pan_duan_correct}
            })
        print('选择题答题情况 ----- ', select_correct_dict)
        print('判断题答题情况 ---- ', determine_correct_dict)
        # 对每道题正确的结果根据题号排序好
        select_correct_dict = dict(sorted(select_correct_dict.items(), key=lambda item: int(item[0])))
        determine_correct_dict = dict(sorted(determine_correct_dict.items(), key=lambda item: int(item[0])))

        return final_reslt, column_dict, select_correct_dict, determine_correct_dict

    # 统分函数（逻辑：分数栏 ---- 遍历分数栏照片名称对应标签的字典A，分别提取名称和标签，再提取试卷的编号那些
    #                         然后如果后缀为1，就根据编号从字典A中查找出对应后缀为2的标签，最后 分数=1后缀标签*10 + 2后缀标签。如果是2的话就跳过）
    def unified_distribution(self, final_reslt, column_dict):
        subjectivity_dict = {}  # 每张试卷每道大题具体分数
        big_topic = {}  # 每张试卷大题、选择、判断题总分

        for filename, prediction in column_dict.items():
            # 分离出试卷编号、题号和题目分数的部分
            parts = filename.split('_')
            shi_juan_idx = parts[0]  # 提出试卷编号
            question_number = parts[1]  # 提出试卷的题号
            distinguish = int(parts[2].split('.')[0])  # 提出题号后面的区分（1,2）
            # 提出现在这个文件名对应的预测结果。并尝试转换预测结果为整数，若出错则赋值为100 ---- 这个是防止预测为了字母
            try:
                first_digit = int(prediction)
            except ValueError:
                first_digit = 100
            if distinguish == 1:
                # 根据文件名的格式，找到对应的第二个文件，提取分数第二部分
                # 例如：0_38_1.jpg 和 0_38_2.jpg 分别表示同一题的两个部分
                second_filename = f'{parts[0]}_{parts[1]}_2.jpg'
                # 也try，如果是有报错就返回100 ---- 这个也是防止预测为了字母
                try:
                    second_digit = int(column_dict.get(second_filename, '0'))
                except ValueError:
                    second_digit = 100
                # 计算总分
                total_score = first_digit * 10 + second_digit
            else:
                continue
            # 预先嵌套试卷的序号字典在subjectivity_dict中
            if shi_juan_idx not in subjectivity_dict:
                subjectivity_dict[shi_juan_idx] = {}
            # 将总分存入对应试卷和题号的字典中
            subjectivity_dict[shi_juan_idx][question_number] = total_score

        # 遍历大题的各题得分，计算出总分：
        for key, value in subjectivity_dict.items():
            value_sum = sum(value.values())  # 将对应里面的所有键值相加
            big_topic[key] = {'大题分数': value_sum}  # 根据原有的键名，将求和后的键值存进去

        final_scores = []  # 创建一个装总分的列表

        # 迭代答题情况，分别提出键和值。然后根据答题情况的键，查找分数栏的键值，然后将选择、判断正确的题目数量 * 2
        for reslt_dict in final_reslt:
            for i, j in reslt_dict.items():
                test_idx = i.split('_')[2]  # 提取序号
                xuan_ze_fraction = j.get('xuan_ze_correct', 'error') * self.select_score
                pan_duan_fraction = j.get('pan_duan_correct', 'error') * self.determine_score
                # 根据序号获取大题分数
                da_ti_fraction = int(big_topic.get(test_idx).get('大题分数'))
                final_scores.append(xuan_ze_fraction + pan_duan_fraction + da_ti_fraction)
                # 存储每类题型分数
                big_topic[test_idx]['选择题分数'] = xuan_ze_fraction
                big_topic[test_idx]['判断题分数'] = pan_duan_fraction

        return subjectivity_dict, final_scores, big_topic  # 返回每张试卷，每到大题的得分、总分、各提醒分数

    def start(self):

        # 1、定义超参数
        BATCH_SIZE = select_number + determine_number + subjectivity_number * 2  # 每张试卷每张试卷送进去
        DEVICE = torch.device("cuda" if torch.cuda.is_available()else "cpu")  # 训练数据集的轮次
        classes_num = 16  # 数据集的类别数

        # 2、构建transforms， 对图像做处理
        transform = transforms.Compose([
            transforms.Resize((64, 64)),
            transforms.Grayscale(num_output_channels=3),  # 将图像转换为灰度图
            transforms.ToTensor(),  # 将图片转换成tensor
            transforms.Normalize((0.1307,), (0.3081,))  # 正则化：降低模型复杂度，防止过拟合
        ])

        # 3、数据加载
        test_set = self.make_sorted_dataset(img_dir=self.test_data_path, transform=transform)
        test_loader = DataLoader(test_set, batch_size=BATCH_SIZE, shuffle=False)

        # 4、加载模型
        model = models.resnet50(pretrained=False)
        model.to(DEVICE)
        # 修改全连接
        num_ftrs = model.fc.in_features  # 获取第二层全连接输入的神经元数量
        model.fc = nn.Linear(num_ftrs, classes_num).to(DEVICE)

        # 5、加载checkpoint并修改全连接
        checkpoint = torch.load(self.model_path)
        model.load_state_dict(checkpoint)

        # 6、定义变量，开始函数调用
        #   整数标签对应真实标签：
        real_label = {'0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7',
                      '8': '8', '9': '9', '10': 'A', '11': 'B', '12': 'C', '13': 'D', '14': 'F', '15': 'T'}

        # 1、-------------------------- 调用函数对试卷进行预测 -----------------------------------------
        #   resul_list ---- 每张试卷的每道题的预测结果
        resul_list = self.test_model(model, DEVICE, test_loader, test_set, batch_size=BATCH_SIZE, real_label=real_label)

        # 2、---------------------------  调用函数，算出每种题型错了多少道题目  -----------------------------------
        #   final_reslt ---- 每张选择、判断题正确的数目
        #   column_dict ---- 每张试卷的每到大题预测结果
        #   select_correct_dict ---- 每张试卷每到选择题正确的数量
        #   determine_correct_dict  ---- 每张试卷每到判断题正确的数量
        final_reslt, column_dict, self.select_correct_dict, self.determine_correct_dict = self.determine(resul_list=resul_list)

        # 3、---------------------------  调用函数，对结果进行最后的统分  ----------------------------------------
        #   final_scores ---- 每张试卷每种题型总分数
        self.subjectivity_dict, self.final_scores, self.question_type_scores = self.unified_distribution(final_reslt=final_reslt, column_dict=column_dict)

        # 计算有多少个人,返回到统分中
        self.people_number = len([f for f in os.listdir(self.test_data_path) if os.path.isdir(os.path.join(self.test_data_path, f))])


# 分数统计
class Statistics:
    global select_number

    def __init__(self, subjectivity_dict, final_scores, select_correct_dict, determine_correct_dict,
                 people_number, subjectivity_score, question_type_scores):
        self.determine_correct_dict = determine_correct_dict  # 每张试卷每道选择题正确情况
        self.select_correct_dict = select_correct_dict  # 每张试卷每道选择题正确情况
        self.subjectivity_dict = subjectivity_dict  # 每张试卷每道大题得分情况
        self.final_scores = final_scores  # 总分列表
        self.people_number = people_number  # 有多少张试卷
        self.subjectivity_score = subjectivity_score  # 大题的满分情况（因为直接用app会报错，因此需要传进来）
        self.question_type_scores = question_type_scores  # 每种题型分数情况

        self.dread_excel_path = os.path.join(home_dir, '姓名.xlsx')  # 学号-姓名表格（用于读取）
        self.excel_path = os.path.join(home_dir, 'test_result.xlsx')  # 分析存储表格
        self.select_row = 10  # 选择题行数(分析开始行数)
        self.start_col = 1  # 开始的列数
        self.items_per_row = 10  # 每行最多10个项目
        self.start()

    # 合并单元格，并设置内容
    def merge_cell(self, sht, start, end_of, content, align):
        sht.range(f'{start}:{end_of}').merge()  # 合并
        sht.range(start).value = content  # 写入
        sht.range(start).api.HorizontalAlignment = align  # 设置对齐方式

    # 单元格内设置内容
    def cell(self, sht, start, content, align):
        sht.range(start).value = content
        sht.range(start).api.HorizontalAlignment = align

    # 设置字体-单个
    def typeface(self, sht, start, word_size):
        cell = sht.range(start)
        cell.api.Font.Name = '微软雅黑'  # 字体名称
        cell.api.Font.Size = word_size  # 字号

    # 题目分析函数
    #   sht ---- sht
    #   dict ---- 题目的字典
    #   row ---- 开始的行数
    #   content ---- 最后一行写入的东西
    #   control ----- 辨别题目是否为大题，是就需要将正确率改为得分率
    def insert(self, sht, dict, row, content, control=False):

        #   提取题目字典的数据
        keys = list(dict.keys())
        values = list(dict.values())

        #   分块写入题号和正确率，每行写入10列
        for i in range(0, len(keys), self.items_per_row):
            end_index = min(i + self.items_per_row, len(keys))  # 每次都是取10个元素，并且是在前面的基础上取

            #   写入题号
            sht.range(row, self.start_col).value = ['题号:'] + keys[i:end_index]
            #   设置对齐方式
            sht.range(row, self.start_col).api.HorizontalAlignment = -4152  # 题号右对齐
            sht.range((row, self.start_col + 1),
                      (row, self.start_col + len(keys[i:end_index]))).api.HorizontalAlignment = -4108  # 设置居中

            # 写入正确率/得分率
            if control == True:
                sht.range(row + 1, self.start_col).value = ['得分率:'] + [f'{int(v / self.people_number * 100)}%' for v in
                                                                          values[i:end_index]]
            else:
                sht.range(row + 1, self.start_col).value = ['正确率:'] + [f'{int(v / self.people_number * 100)}%' for v in
                                                                 values[i:end_index]]

            #   设置对齐方式
            sht.range(row + 1, self.start_col).api.HorizontalAlignment = -4152  # 题号右对齐
            sht.range((row + 1, self.start_col + 1),
                      (row, self.start_col + len(keys[i:end_index]))).api.HorizontalAlignment = -4108  # 设置居中

            row += 2  # 每次写入两行（题号行和正确率行）

        self.merge_cell(sht, f'a{row}', f'k{row}', '', -4108)
        self.merge_cell(sht, f'a{row + 1}', f'k{row + 1}', content, -4108)
        self.typeface(sht, f'a{row + 1}', 10)
        return row + 2  # 返回现在操作后的下一行数

    # 大题情况
    #   subjectivity_dict ---- 大题字典
    #   subjectivity_list ---- 每道题目的分数
    #   subjectivity_row ---- 行数
    def subjectivity(self, sht, subjectivity_dict, subjectivity_list, subjectivity_row):
        # 大致思路：
        #   （1）先将题目做成一个列表。还要一个每道题目的分数列表
        #   （2）遍历题目，再在里面遍历所有试卷的那一道题目，将所有值相加得到总分A
        #   （3）（总分A / 总人数）/ 那道题目总分 得到得分率列表

        subjectivity_situation = {}
        # 抽取大题题号
        one_values = next(iter(subjectivity_dict.values()))  # 提取第一张试卷的题目对应分数字典
        topic_list = one_values.keys()  # 将题号提出

        # 遍历题号，求出总分、占比
        for idx, topic in enumerate(topic_list):  # 遍历题号
            fraction = 0  # 存储每道题的分数
            for values in subjectivity_dict.values():  # 大题题目对应分数字典
                fraction += values.get(topic)  # 将所有人每道题目的分数相加

            fraction_proportion = fraction / subjectivity_list[idx]  # 先将总分除于满分，再在insert函数除于总人数 和 * 100
            subjectivity_situation[topic] = fraction_proportion  # 将分数相加的总分存为字典

        # 调用写入函数，将情况进行写入：
        total_score_row = self.insert(sht, subjectivity_situation, subjectivity_row, '总分分析', control=True)

        return total_score_row

    # 总分分析函数（list是所有人的总分）
    def total_score(self, sht, total_score_list, total_score_row):
        interval = [0, 30, 40, 50, 60, 70, 80, 90, 101]  # 定义分数区间，由左右两个相邻的区间组成。开闭区间由pd.cut参数决定
        label = ['0-30', '30-39', '40-49', '50-59', '60-69', '70-79', '80-89', '90-100']

        score_bins = cut(total_score_list, bins=interval, labels=label, right=False)
        total_score_number = score_bins.value_counts().sort_index()  # 键：区间，值：个数
        total_score_proportion = (total_score_number / self.people_number) * 100  # 人数
        total_score_proportion = total_score_proportion.round().astype(int)  # 求占比

        #   提取题目字典的数据
        keys = list(dict(total_score_number).keys())
        values_number = list(dict(total_score_number).values())
        values_proportion = list(dict(total_score_proportion).values())

        #   写入分段
        sht.range(total_score_row, self.start_col).value = ['分段'] + keys
        sht.range(total_score_row, self.start_col).api.HorizontalAlignment = -4152
        sht.range((total_score_row, self.start_col + 1),
                  (total_score_row, self.start_col + len(keys))).api.HorizontalAlignment = -4108  # 里面的那个范围也是不到右边数的

        # 写入人数列
        sht.range(total_score_row + 1, self.start_col).value = ['人数'] + values_number
        sht.range(total_score_row + 1, self.start_col).api.HorizontalAlignment = -4152
        sht.range((total_score_row + 1, self.start_col + 1),
                  (total_score_row, self.start_col + len(keys))).api.HorizontalAlignment = -4108

        sht.range(total_score_row + 2, self.start_col).value = ['占比(%)'] + [f'{i}%' for i in values_proportion]
        sht.range(total_score_row + 2, self.start_col).api.HorizontalAlignment = -4152
        sht.range((total_score_row + 2, self.start_col + 1),
                  (total_score_row, self.start_col + len(keys))).api.HorizontalAlignment = -4108

    # 根据学号查找行数(题型分数存储用)
    def find_row_by_student_id(self, sht, student_id, length):
        # 获取学号列的所有数据
        student_ids = sht.range(f'A2:A{length + 1}').value  # 查找这一列所有学号(+1是为了抵消掉学号那个)
        # 查找对应学号的行号
        for index, sid in enumerate(student_ids, start=2):  # start=2表示index从2开始
            if sid == student_id:
                return index  # 返回行号
        return None  # 如果没找到，返回 None

    # 每种题型分数存储
    # 类型分数统计
    def types_score(self, sht2):
        # 读取姓名、学号
        app = xw.App(visible=False)
        wb = app.books.open(self.dread_excel_path)
        sht = wb.sheets[0]

        data = dict(sht.range('A1').expand().value)
        int_data = {int(k): v for k, v in data.items()}

        # 写入新工作表
        sht2.range(f'a1: a{len(int_data)}').options(transpose=True).value = ['学号'] + list(int_data.keys())
        sht2.range(f'b1:b{len(int_data)}').options(transpose=True).value = ['姓名'] + list(int_data.values())

        # 遍历学号，然后查找行数，然后将对应学号的的字典的三个值写入
        for student_id in self.question_type_scores.keys():  # 遍历学号
            student_row = self.find_row_by_student_id(sht2, int(student_id), len(int_data))  # 根据学号查找对应行数
            sht2.range('c1').value = ['选择题', '判断题', '大题', '总分']
            # 获取对应学号的分数字典，再分别获取对应类型分数
            sht2.range(f'c{student_row}').value = self.question_type_scores.get(str(student_id)).get('选择题分数')
            sht2.range(f'd{student_row}').value = self.question_type_scores.get(str(student_id)).get('判断题分数')
            sht2.range(f'e{student_row}').value = self.question_type_scores.get(str(student_id)).get('大题分数')
            sht2.range(f'f{student_row}').value = sum(self.question_type_scores.get(str(student_id)).values())  # 填入总分总分

    def start(self):
        app = xw.App(visible=True, add_book=False)
        wb = app.books.add()  # 创建工作簿
        sht = wb.sheets['sheet1']  # 创建工作表
        sht2 = wb.sheets.add('sheet2')

        # 写入内容内容
        self.merge_cell(sht, 'a1', 'k1', '请替换为自己的标题', -4108)
        self.merge_cell(sht, 'a2', 'k2', '', -4108)
        self.merge_cell(sht, 'a3', 'k3', '成绩登记表', -4108)
        self.merge_cell(sht, 'a4', 'k4', '', -4108)
        self.cell(sht, 'a5', '教学班:', -4152)
        self.merge_cell(sht, 'b5', 'k5', '', -4108)
        self.cell(sht, 'a6', '开课学院:', -4152)
        self.merge_cell(sht, 'b6', 'c6', '', -4108)
        self.merge_cell(sht, 'd6', 'e6', '任课教师:', -4152)
        self.merge_cell(sht, 'f6', 'g6', '', -4108)
        self.cell(sht, 'h6', '考核方式:', -4152)
        self.merge_cell(sht, 'i6', 'k6', '', -4108)
        self.cell(sht, 'a7', '课程名称:', -4152)
        self.merge_cell(sht, 'b7', 'c7', '', -4108)
        self.merge_cell(sht, 'd7', 'e7', '课程代码:', -4152)
        self.merge_cell(sht, 'f7', 'g7', '', -4108)
        self.cell(sht, 'h7', '学分:', -4152)
        self.merge_cell(sht, 'i7', 'k7', '', -4108)
        self.merge_cell(sht, 'a8', 'k8', '', -4108)
        self.merge_cell(sht, 'a9', 'k9', '选择题情况', -4108)

        # 设置字体
        #   前面的表头
        self.typeface(sht, 'a1', 16)
        self.typeface(sht, 'a3', 14)
        self.typeface(sht, 'a4:k8', 10)
        #   后面的所有区域
        self.typeface(sht, 'a5:k50', 9)

        # 写入选择题情况
        determine_row = self.insert(sht=sht, dict=self.select_correct_dict, row=self.select_row, content='判断题情况')

        # 写入判断题情况
        subjectivity_row = self.insert(sht, dict=self.determine_correct_dict, row=determine_row, content='大题情况')

        # 写入大题情况
        total_score_row = self.subjectivity(sht, subjectivity_dict=self.subjectivity_dict,
                                            subjectivity_list=self.subjectivity_score, subjectivity_row=subjectivity_row)

        # 总分分析
        self.total_score(sht, total_score_list=self.final_scores, total_score_row=total_score_row)

        # 每种题型分数存储
        self.types_score(sht2)

        wb.save(self.excel_path)

        print('保存完毕')


if __name__ == '__main__':
    root = Tk()
    root.geometry('1200x600+200+100')
    app = Application(master=root)
    root.mainloop()

