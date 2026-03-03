import re
import os
import glob
import PIL as pil  # 直接将Image库到过来会报错（应该是库冲突）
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
import torch.nn.functional as F
import sys
from torch.optim.lr_scheduler import ReduceLROnPlateau
from collections import defaultdict
import random
import torch.optim as optim
from tkinter import messagebox


# 获取资源文件路径的函数
def resource_path(relative_path):
    """ 处理打包后的路径问题 """
    if hasattr(sys, '_MEIPASS'):
        # 如果是打包后的可执行文件，资源会在_MEIPASS路径中
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# 文件的路径
resnet_path = resource_path('resnet_epoch-9.pth')  # resnet 的最好权重文件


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
        Button(self, text='点击选择试卷识别主目录', command=self.home_directory,
               font=('宋体', 17)).grid(row=0, column=0, columnspan=2, pady=(50, 15))
        # 选择扫描位置文件夹
        Button(self, text='点击选择扫描出来的数据集图片存储的文件夹', command=self.scan,
               font=('宋体', 17)).grid(row=1, column=0, columnspan=2, pady=(15, 15))
        # 开始裁剪、预处理、微调
        Button(self, text='开始训练模型', command=self.Fine_tuning, font=('宋体', 17)).grid(
            row=2, column=0, columnspan=2, pady=(15, 15))
        Label(self, text='******** 温馨提示 ********',  font=('宋体', 18)).grid(
            row=3, column=0, columnspan=2, padx=(0, 0), pady=(20, 20))
        Label(self, text='·训练模型需要时间，软件卡顿为正常现象\n  预计训练时间30分钟，请您耐心等待\n'
                         '\n·模型训练好后会弹出模型文件名称,\n  请记住该名称，改卷时需要使用\n'
                         '\n·模型准确率达不到99.6%，请再次\n  点击‘开始训练’', font=('宋体', 17), justify='left').grid(
            row=4, column=0, columnspan=2, pady=(0, 20))

    def home_directory(self):
        # 定义主目录文件夹
        self.home_dir = askdirectory(title='上传主目录', initialdir='E:/')  # 打开文件夹

    # 打开扫描文件夹
    def scan(self):
        # 定义扫描出来的图片文件夹
        self.scan_dir = askdirectory(title='扫描文件夹', initialdir='E:/')
        print(self.scan_dir)

    def Fine_tuning(self):
        # 定义主文件夹
        route = mkdir_train(route=self.home_dir, path='sample')
        # 裁剪
        cropping = Cropping(route=route, scan_dir=self.scan_dir)
        # 预处理
        pretreatment = Pretreatment(route=route, input_dir=cropping.input_dir)  # 后面的是裁剪出来的文件夹名称
        # 数据增强
        enhance = Enhance(route, pretreatment.final_dir)  # 后面是预处理出来的文件夹名称
        # 打标签
        labeling = Labeling(route=route, input_dir=enhance.out_dir)  # 后面是增强之后的文件夹名称
        # 进行微调
        jogging = Jogging(route=route, data_set=labeling.data_set_specific)

        # 关闭tk窗口
        self.master.destroy()
        messagebox.showinfo('最好模型权重文件', f'最优模型位于{jogging.model_path}下，准确率最为{jogging.best_acc}')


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


# 1、------------------ 实现功能：对裁剪后保存 ----------------------------
class Cropping:
    def __init__(self, route, scan_dir):
        self.route = route
        self.scan_dir = scan_dir
        self.start()  # 开始调用各函数

    # 1、******************************** 扫描出来的图片进行旋正 ***********************************
    def rotate(self, route, scan_route, Before_Treatment):
        # -------------------------  对扫描出来的图片进行转正  -------------------------------
        # 读取image文件夹下的所有jpg照片路径
        img_list = glob.glob(os.path.join(scan_route, '*jpg'))
        for img in img_list:  # 用循环遍历上面的照片路径
            image = pil.Image.open(img)  # 打开照片
            # 横着的情况
            if re.match(r'heng', os.path.basename(img)):
                image = image.rotate(-90, expand=True)
            # 完全倒过来的情况
            elif re.match(r'dao', os.path.basename(img)):
                image = image.rotate(180, expand=True)
            # 正的情况
            else:
                pass
            image_path = os.path.join(route, Before_Treatment, os.path.basename(img))
            image.save(image_path)  # 保存照片。前面是文件夹名，后面是分割出来的照片名称（还是原本的名称）
        # print("所有图片已全部旋正")

    # 2、*************************** 裁剪字母 ****************************
    def cropping_letter(self, route, Before_Treatment, out_iamge_frame, with_frame_wide_drop,
                 with_frame_wide, with_frame_tall, pattern):
        count = 1
        # -------------------------   对旋转出来的字母图片进行裁剪    ---------------------------
        # 从旋正了的所有图片中读取有letter名的图片
        img_list = [img for img in glob.glob(os.path.join(route, Before_Treatment, '*jpg'))
                    if re.search(pattern, os.path.basename(img))]
        for my_image in img_list:
            # 读取照片
            image1 = cv2.imread(my_image)
            # 将BGR转化成BGR色彩格式的照片
            image1 = cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)
            new_image = image1.copy()  # 复制图片
            # print("尺寸", image.shape)
            # 每一张图片都初始化一下有框的起点，因为下面起点会不断迭代增加的
            with_frame_tall_drop = 256
            lie_biao = ['A', 'B', 'C', 'D', 'F', 'T']
            qu_zi_mu = 0
            for j in range(12):
                name = "zi_mu"
                num = lie_biao[qu_zi_mu]
                qu_zi_mu += 1
                # 迭代每一列列(range中从第二个格子开始)  注：第二个数是最后一列，要加1才行
                for arrange_wide in range(with_frame_wide_drop, with_frame_wide_drop+(with_frame_wide*10), with_frame_wide):
                    # 根据像素坐标裁剪 ------------ 注：这里的切片是到右边那个数的（行不变，裁列）
                    new_image2 = new_image[with_frame_tall_drop:with_frame_tall_drop + with_frame_tall,
                                 arrange_wide:arrange_wide + with_frame_wide, :]
                    # 生成保存图片路径（包含名称）
                    output_file1 = os.path.join(route, out_iamge_frame, f"{name}_{num}_{count}.jpg")
                    # 将RGB转换回BGR
                    new_image_bgr = cv2.cvtColor(new_image2, cv2.COLOR_RGB2BGR)
                    # 将图片保存到目录
                    cv2.imwrite(output_file1, new_image_bgr)
                    # 换列
                    count += 1
                with_frame_tall_drop += with_frame_tall
                if with_frame_tall_drop == 256 + with_frame_tall * 6:
                    qu_zi_mu = 0
    # 第一次是11，第二次是21
    # 一张图片迭代完一次T后后面的count要加10

    # 3、************************** 裁剪数字 ********************************
    def cropping_num(self, route, Before_Treatment, out_iamge_frame, with_frame_wide_drop,
                 with_frame_wide, with_frame_tall, pattern):
        # 读取旋转出来的所有图片
        img_list = [img for img in glob.glob(os.path.join(route, Before_Treatment, '*jpg'))
                    if re.search(pattern, os.path.basename(img))]
        for my_image in img_list:
            # 读取照片
            image1 = cv2.imread(my_image)
            # 将BGR转化成BGR色彩格式的照片
            image1 = cv2.cvtColor(image1, cv2.COLOR_BGR2RGB)
            new_image = image1.copy()  # 复制图片
            # 赋值
            count = self.global_count
            # 有框的高起点在这定义（每一张图片都初始化一下，因为下面起点会不断迭代增加的）
            with_frame_tall_drop = 256
            num = 0  # 数字名称
            name = "shu_zi"  # 区分是数字还是字母
            for j in range(12):
                # 迭代每一列列(range中从第二个格子开始)  注：第二个数是最后一列，要加1才行
                for arrange_wide in range(with_frame_wide_drop, with_frame_wide_drop+(with_frame_wide*10), with_frame_wide):
                    # 根据像素坐标裁剪 ------------ 注：这里的切片是到右边那个数的（行不变，裁列）
                    new_image2 = new_image[with_frame_tall_drop:with_frame_tall_drop + with_frame_tall,
                                 arrange_wide:arrange_wide + with_frame_wide, :]
                    # 生成保存图片路径（包含名称）
                    output_file1 = os.path.join(route, out_iamge_frame, f"{name}_{num}_{count}.jpg")  # 带框
                    # 将RGB转换回BGR
                    new_image_bgr = cv2.cvtColor(new_image2, cv2.COLOR_RGB2BGR)
                    # 将图片保存到目录
                    cv2.imwrite(output_file1, new_image_bgr)
                    # 数字名称增加
                    num += 1
                # 执行完每一行将后缀清为1
                count += 1
                num = 0
                # 换行
                with_frame_tall_drop += with_frame_tall
            self.global_count = count

    # 4、********************** 定义调用函数 *************************
    def start(self):
        # 定义文件夹名称
        self.input_dir = 'cropping'  # 裁剪出来的文件夹
        Before_Treatment = 'Before_Treatment'  # 旋正出来的文件夹
        # 创建文件夹
        #   1、创建旋正出来的文件夹
        mkdir_train(route=self.route, path=Before_Treatment)
        #   2、创建存放裁剪后图片文件夹(因为字母和数字都是在同一文件夹下，因此不能用两次mkdir_train创建)
        mkdir_train(route=self.route, path=self.input_dir)
        # 对扫描出来的图片进行旋正
        self.rotate(route=self.route, scan_route=self.scan_dir, Before_Treatment='Before_Treatment')
        # 裁剪旋正后的数字图片
        self.global_count = 1  # 定义用于裁剪图片时区分的全局变量
        self.cropping_num(route=self.route, Before_Treatment=Before_Treatment, out_iamge_frame=self.input_dir,
                          with_frame_wide_drop=165, with_frame_wide=296, with_frame_tall=345, pattern='num')
        # 裁剪旋正后的字母图片
        self.cropping_letter(route=self.route, Before_Treatment=Before_Treatment, out_iamge_frame=self.input_dir,
                             with_frame_wide_drop=165, with_frame_wide=296, with_frame_tall=345, pattern='letter')

        print('1、*********************  图片裁剪成功  **********************')


# 2、------------------ 实现功能：对图像进行预处理（缩放、转灰度、像素翻转）后保存 ----------------------------
# 定义像素翻转函数
class InvertColor:
    def __call__(self, tensor):
        return 1 - tensor  # 对像素值进行反转


class Pretreatment:
    def __init__(self, route, input_dir):
        self.route = route  # 主文件夹
        self.input_dir = input_dir
        self.start()

    # 二值化处理
    def binarzation(self, img, th=80):
        img = np.array(img)  # 转化为NumPy数组
        bin = np.copy(img)
        bin[img >= th] = 255  # 使用255表示白色
        bin[img < th] = 0  # 使用0表示黑色
        return pil.Image.fromarray(bin)  # 将numpy数组转换回PIL图像

    # 简单处理函数
    def handle(self, route, input_dir, output_dir):
        # 定义图像预处理操作
        preprocess = transforms.Compose([
            transforms.Resize((128, 128)),  # 缩放
            transforms.Grayscale(num_output_channels=1),  # 将图像转换为灰度图
            transforms.ToTensor(),  # 转Tensor
            InvertColor()  # 像素翻转
        ])
        # 遍历输入目录中的所有图像文件并进行预处理
        for filename in os.listdir(os.path.join(route, input_dir)):
            # 连接图片路径
            image_path = os.path.join(route, input_dir, filename)
            # 打开图像
            image = pil.Image.open(image_path)

            # 调用transforms函数
            preprocessed_image = preprocess(image)

            # 将Tensor转回PIL图像以便保存
            transformed_image = transforms.ToPILImage()(preprocessed_image)

            # 对图像进行二值化处理
            transformed_image = self.binarzation(transformed_image)

            # print(f'名称：{filename}, 维度:{preprocessed_image.shape}')

            # plt.subplot(121)
            # plt.imshow(image, cmap='gray')
            #
            # plt.subplot(122)
            # plt.imshow(transformed_image,cmap='gray')
            # plt.show()

            # 连接保存图片路径
            output_path = os.path.join(route, output_dir, filename)
            # 保存图片
            transformed_image.save(output_path)

        # print("所有图像已预处理完毕并保存到输出目录。")

    # 二次裁剪函数
    def singulation(self, route, output_dir, final_dir):
        img_list = glob.glob(os.path.join(route, output_dir, '*.jpg'))
        for img_path in img_list:
            # 读取图片
            image = cv2.imread(img_path)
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
            contours = sorted(contours, key=lambda i: cv2.contourArea(i),
                              reverse=True)  # 这里根据面积去划分轮廓大小，然后去第二个裁剪即可（里面的那一层框）
            # print(f'{filename} ---- {len(contours)}')
            # 返回里面那一层轮廓的坐标(x,y) ---- 轮廓的左上角点（最外）， w，h分别是轮廓的宽和高
            x, y, w, h = cv2.boundingRect(contours[1])
            # 将图像转化为RGB用于裁剪，伪RGB，因为本来是单通道的
            # image1 = cv2.cvtColor(binary, cv2.COLOR_BGR2RGB)
            # new_image = image1[y + 2:y + h - 3, x + 2:x + w - 3, :]  # ‘找点’文档下面有说明

            new_image = binary[y + 2:y + h - 3, x + 2:x + w - 3]  # 仍是单通道

            # 对裁剪后的图片进行保存
            out_put_file = os.path.join(route, final_dir, os.path.basename(img_path))

            # new_image_bgr = cv2.cvtColor(new_image, cv2.COLOR_RGB2BGR)

            cv2.imwrite(out_put_file, new_image)

    def start(self):
        # 定义文件夹名称：
        output_dir = 'pretreatment'  # 二值化等处理后文件夹
        self.final_dir = 'final_dir'  # 将框裁剪掉的文件夹
        # 创建文件夹
        mkdir_train(self.route, output_dir)
        mkdir_train(self.route, self.final_dir)
        # 开始调用
        self.handle(route=self.route, input_dir=self.input_dir, output_dir=output_dir)
        self.singulation(route=self.route, output_dir=output_dir, final_dir=self.final_dir)
        print('2、*********************  图片预处理成功  **********************')


# 数据增强
class Enhance:

    def __init__(self, route, in_dir):
        self.route = route  # 总路径
        self.in_dir = in_dir  # 输入文件夹名
        self.out_dir = 'enhance'  # 输出文件夹名
        self.call()

    # 平移
    def translation(sefl, image, x, y):  # +x ---- 向右，+y ---- 向下
        imagenfo = image.shape
        height = imagenfo[0]
        width = imagenfo[1]

        mat_translation = np.float32([[1, 0, x], [0, 1, y]])
        dst = cv2.warpAffine(image, mat_translation, (width, height))

        return dst

    # 控制角度旋转
    #   angle ---- 旋转角度(当为负数时逆时针旋转)，multiple ---- 放大倍数。为正为逆时针
    def overturn_angle(sefl, image, angle=15, multiple=1):
        w = image.shape[1]
        h = image.shape[0]

        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, multiple)
        image = cv2.warpAffine(image, M, (w, h))

        return image

    # 高斯模糊
    def vague(sefl, image):  # (7, 7) ---- 模糊时用到的卷积核大小， 1.5 ---- 模糊时用到的标准差
        blur = cv2.GaussianBlur(image, (7, 7), 1.5)

        return blur

    # 椒盐噪声
    def noise(sefl, image, percetage=0.003):  # 0.05 ---- 添加噪声的比例
        SP_NoiseImg = image.copy()
        SP_NoiseNum = int(percetage * image.shape[0] * image.shape[1])  # 计算需要添加招生的像素数
        for i in range(SP_NoiseNum):
            randR = np.random.randint(0, image.shape[0])
            randG = np.random.randint(0, image.shape[1])
            if np.random.randint(0, 2) == 0:
                SP_NoiseImg[randR, randG] = 0
            else:
                SP_NoiseImg[randR, randG] = 255
        return SP_NoiseImg

    # 任意角度循环
    def overturn_angle_loop(self, image_list, angle, name='_angle_'):
        for image_path in image_list:
            # 划分出文件名和文件夹路径
            file_name = os.path.basename(image_path)
            image = cv2.imread(image_path)
            image = self.overturn_angle(image, angle)  # 进行调用
            file_list = file_name.split("_")
            final_path = os.path.join(self.route, self.out_dir, file_list[0] + '_' + file_list[1] + '_' + file_list[2]
                                      + name + file_list[3])  # 在标签和后面的序号加后缀中间加一个操作名称
            cv2.imwrite(final_path, image)  # file_path[:-4] ---- 字符串切片。表示从第一个字符到倒数第四个字符（不包括第四个）

    # 平移循环
    def translation_loop(self, image_list, x, y, name='_translation_'):
        for image_path in image_list:
            # 划分出文件名和文件夹路径
            file_name = os.path.basename(image_path)
            image = cv2.imread(image_path)
            # 调用
            image = self.translation(image, x, y)
            file_list = file_name.split("_")
            final_path = os.path.join(self.route, self.out_dir, file_list[0] + '_' + file_list[1] + '_' + file_list[2]
                                      + name + file_list[3])  # 在标签和后面的序号加后缀中间加一个操作名称
            cv2.imwrite(final_path, image)  # file_path[:-4] ---- 字符串切片。表示从第一个字符到倒数第四个字符（不包括第四个）

    # 高斯模糊循环
    def vague_loop(self, image_list, name='_vague_'):
        for image_path in image_list:
            # 划分出文件名和文件夹路径
            file_name = os.path.basename(image_path)
            image = cv2.imread(image_path)
            # 调用
            image = self.vague(image)
            # 拆分
            file_list = file_name.split("_")
            final_path = os.path.join(self.route, self.out_dir, file_list[0] + '_' + file_list[1] + '_' + file_list[2]
                                      + name + file_list[3])  # 在标签和后面的序号加后缀中间加一个操作名称
            cv2.imwrite(final_path, image)  # file_path[:-4] ---- 字符串切片。表示从第一个字符到倒数第四个字符（不包括第四个）

    # 椒盐噪声循环
    def noise_loop(self, image_list, name='_noise_'):
        for image_path in image_list:
            # 划分出文件名和文件夹路径
            file_name = os.path.basename(image_path)
            image = cv2.imread(image_path)
            # 调用
            image = self.noise(image)
            file_list = file_name.split("_")
            final_path = os.path.join(self.route, self.out_dir, file_list[0] + '_' + file_list[1] + '_' + file_list[2]
                                      + name + file_list[3])  # 在标签和后面的序号加后缀中间加一个操作名称
            cv2.imwrite(final_path, image)  # file_path[:-4] ---- 字符串切片。表示从第一个字符到倒数第四个字符（不包括第四个）

    def call(self):
        # 创建输出文件夹
        mkdir_train(self.route, self.out_dir)
        # 读取文件夹下所有图片
        image_list = glob.glob(os.path.join(self.route, self.in_dir, '*.jpg'))

        # 高斯模糊
        self.vague_loop(image_list)

        # 旋转
        self.overturn_angle_loop(image_list, 10, '_angle--10_')
        self.overturn_angle_loop(image_list, 10, '_angle-10_')

        # 平移
        self.translation_loop(image_list, 10, 0, '_translation-right_')  # 右
        self.translation_loop(image_list, -10, 0, '_translation-left_')  # 左
        self.translation_loop(image_list, 0, 7, '_translation-below_')  # 下
        self.translation_loop(image_list, 0, -10, '_translation-above_')  # 上
        # self.translation_loop(image_list, 10, -10, '_translation-upper-right_')  # 右上
        # self.translation_loop(image_list, 10, 7, '_translation-lower-right_')  # 右下
        # self.translation_loop(image_list, -10, -10, '_translation-upper-left_')  # 左上
        # self.translation_loop(image_list, -10, 7, '_translation-lower-left_')  # 左下

        # 椒盐噪声
        self.noise_loop(image_list)

        print('3、*********************  数据增强成功  **********************')


# 3、------------------ 实现功能：数据集划分，训练模型 ----------------------------
# 给详细划分训练集、测试集单独开一个创建文件夹的函数
def mkdir_one(path):
    if not os.path.exists(os.path.join(*path)):
        os.makedirs(os.path.join(*path))


# 打标签
class Labeling:

    def __init__(self, route, input_dir):
        self.route = route
        self.input_dir = input_dir
        self.start()

    # ------------------------ 给每张图片打标签，并做大概划分训练集、测试集函数（有分层抽样） -------------------------------
    def division_1(self, route, input_dir, label_file, data_set_probably, train, test):

        # ---------------- 对所有图片记录标签 ----------------
        # 思路：
        #   （1）读取所有文件
        #   （2）分割出标签和名称
        #   （3）将图片名称写进name列下，标签写到label列下

        img_list = glob.glob(os.path.join(route, input_dir, '*jpg'))  # 读取所有图片
        data_file = os.path.join(route, label_file)  # 设置标签表格路径

        # 创建一个空字典，这个字典的键值是一个列表，也就是说对同一个键不断加值会一直加到列表中去
        labels = defaultdict(list)

        # 记录标签和照片名
        with open(data_file, 'w') as f:
            f.write('name,label\n')
            for i in img_list:
                # 取出图片文件名
                name = os.path.basename(i)
                # 划分出标签
                label = name.split('_')[2]
                # 当访问的键不存在时会创建该键。由于该字典性质，同一标签（键）时，值会加到同一个列表（键值列表）中去
                labels[label].append(i)
                f.write(f'{name},{label}\n')

        # -------------- 分层抽样 ------------------
        # label是标签（键），paths是同一标签的所有路径（带照片名），也就是键值
        for label, paths in labels.items():
            # 获取每一类应该抽给测试集的照片数
            test_num = int(len(paths) * 0.2)
            # 随机抽取该数量照片路径（带照片名），以列表形式返回
            test_paths = random.sample(paths, test_num)
            # 将paths中没有被抽取当测试集的全部放到训练集，以列表形式返回
            train_paths = [p for p in paths if p not in test_paths]

            # 将测试集/训练集的照片列表所有照片复制到测试集/训练集
            for path in test_paths:
                shutil.copy(path, os.path.join(route,data_set_probably, test))
            for path in train_paths:
                shutil.copy(path, os.path.join(route, data_set_probably, train))

        # print("训练集、测试集划分完毕，一共划分了20%的照片")

    # ------------------ 为每一个标签创建文件夹，并将图片放到对应类 -------------------
    def division_2(self, route, label_file, data_set_probably, original_train, original_test, data_set_specific, train, test):
        # 读取csv文件，生成照片名字：标签字典
        with open(os.path.join(route, label_file), 'r') as f:  # 打开csv文件
            lines = f.readlines()[1:]  # 返回一个列表，里面是字符串，每一行， 为一个元素。元素格式：‘名字，标签’
            tokens = [i.rstrip().split(',')for i in lines]  # rstrip是去掉字符串末尾的空白字符，总体返回一个列表,每一个元素 ---- [name, label]
            idx_label = dict(((idx, label) for idx, label in tokens))  # 以字典的格式存储

        # 复制训练集
        for images_train_file in os.listdir(os.path.join(route, data_set_probably, original_train)):
            label = idx_label[images_train_file]
            mkdir_one([route, data_set_specific, train, label])
            shutil.copy(os.path.join(route, data_set_probably, original_train, images_train_file), os.path.join(route, data_set_specific, train, label))
        # print('已为训练集每一类生成标签文件夹并全部复制相应图片')

        # 复制测试集
        for images_test_file in os.listdir(os.path.join(route, data_set_probably, original_test)):
            label = idx_label[images_test_file]
            mkdir_one([route, data_set_specific,  test, label])
            shutil.copy(os.path.join(route, data_set_probably, original_test, images_test_file), os.path.join(route, data_set_specific, test, label))
        # print('已为验证集集每一类生成标签文件夹并全部复制相应图片')
        print('4、*********************  训练集划分成功  **********************')

    def start(self):
        # 定义文件夹
        data_set_probably = 'data_set_probably'  # 大概划分数据集的总文件夹
        self.data_set_specific = 'data_set_specific'  # 具体划分数据集的总文件夹
        train = 'train'  # 训练文件夹名（大概、具体都用）
        test = 'test'  # 测试文件夹名（大概、具体都用）
        label_file = 'label.csv'
        # 创建文件夹
        #   总的
        mkdir_train(route=self.route, path=data_set_probably)  # 创建大概划分的总文件夹
        mkdir_train(route=self.route, path=self.data_set_specific)  # 创建具体划分的总文件夹
        #   里面的
        mkdir_train(route=self.route, path=os.path.join(data_set_probably, train))  # 大概的训练集文件夹
        mkdir_train(route=self.route, path=os.path.join(data_set_probably, test))  # 大概的测试集文件夹
        mkdir_train(route=self.route, path=os.path.join(self.data_set_specific, train))  # 具体的训练集文件夹
        mkdir_train(route=self.route, path=os.path.join(self.data_set_specific, test))  # 具体的测试集文件夹
        self.division_1(route=self.route, input_dir=self.input_dir, label_file=label_file,
                        data_set_probably=data_set_probably, train=train, test=test)
        self.division_2(route=self.route, label_file=label_file, data_set_probably=data_set_probably,
                        original_train=train, original_test=test, data_set_specific=self.data_set_specific,
                        train=train, test=test)


# 训练
class Jogging:

    def __init__(self, route, data_set):
        self.route = route  # 文件夹
        self.data_set = data_set  # 划分好的数据集文件夹
        self.start()
        self.random_seed()

    def train_model(self, model, device, train_loader, optimizer, epoch):
        # 将模型调整训练模式（会自动启用Dropout、Batch Normalization等）
        model.train()
        # batch_index ---- 下标 ， data ---- 图片 ， target ---- 图片对应标签（图片是5，标签就是5）  注：batch_index这个序号是enumerate配置的
        # target ----  tensor([0, 8, 1, 0, 0, 1, 6, 6, 5, 1, 4, 6, 6, 9, 3, 2])
        for batch_index, (data, target) in enumerate(train_loader):  # data ----  torch.Size([16, 1, 28, 28])
            # 将图片和标签部署到device上去,即放到gpu上去
            data, target = data.to(device), target.to(device)
            # 梯度初始化为0,每一步都需要将梯度初始化为0
            optimizer.zero_grad()
            # 训练后的结果
            output = model(data)
            # 用损失函数计算一个批次（batch_size）的图片损失
            loss = F.cross_entropy(output, target)  # 训练结果 + 真实值
            # 进行一次反向传播，计算梯度
            loss.backward()
            # 更新反向传播优化后的网络参数（权重、偏置）
            optimizer.step()
            # 打印loss值
    # loss原本输出 ----  tensor(2.2980, device='cuda:0', grad_fn= < NllLossBackward0 >)
    #                       解释：2.2980：真实值与预测值的差值（通过损失函数计算得出），dievice=‘cuda:0’：表示前面的张量存储在gpu上，grad_fn = < NllLossBackward0 >：表示前面的张量是通过某<NllLossBackward0>操作得到的

        # # 查看优化器的学习率
        # for param_group in optimizer.param_groups:
        #     print("学习率: ", param_group['lr'])

        print("训练 ----  第{}轮/t Loss损失 : {:.6f}".format(epoch, loss.item()))

    def test_model(self, model, device, test_loader, optimizer, scheduler, epoch):
        # 直接开始模型验证（禁用Dropout、Batch Normalization参数与训练模型不同）
        model.eval()
        # 正确个数
        correct = 0.0
        # 准确率
        val_acc = 0.0
        # 测试损失
        test_loss = 0.0
        # 最优模型
        best_acc = 0.0
        best_epoch = 0
        with torch.no_grad():  # 不会计算梯度， 也不会进行反向传播
            for data, target in test_loader:  # 提取照片和标签
                # 将图片和标签都部署到device上
                data, target = data.to(device), target.to(device)
                # 将测试数据传播神经网络，返回测试结果
                output = model(data)
                # 计算测试损失
                test_loss += F.cross_entropy(output, target).item()  # item（）可写在这，也可像训练函数一样
                # 找到概率值最大的下标
                pred = output.max(1, keepdim=True)[1]  # output.max（）返回的的是 [最大概率值，标签]
                # 或者：
                #   pred = torch.max(output,dim=1)
                #   pred = output.argmax(dim=1)
                # 累计预测正确的个数
                correct += pred.eq(target.view_as(pred)).sum().item()
                val_acc = 100.0 * correct / len(test_loader.dataset)
            # 计算平均损失值
            test_loss /= len(test_loader.dataset)
            print('学习率 ---- ', optimizer.param_groups[0]['lr'])
            # 调整学习率
            scheduler.step(test_loss)
            print("验证 ---- 平均loss损失值 : {:.4f}, 正确率 : {:.3f}/n".format(
                test_loss, val_acc))
            print()

            # 最优模型保存
            if val_acc > best_acc:
                best_acc = round(val_acc, 3)
                best_epoch = epoch
                torch.save(model.state_dict(), os.path.join(self.model_path, '最优模型.pth'))

        return best_acc, best_epoch

    # 给各个库设置随机种子(下面所有库使用之间需先调用该函数用于初始化)
    def random_seed(self, seed=11):
        torch.manual_seed(seed)  # 设置torch的cpu上的随机种子
        torch.cuda.manual_seed(seed)  # 设置torch的gpu上的随机种子
        torch.cuda.manual_seed_all(seed)  # 如果有多个gup，就给所有gpu设定一样的随机种子
        # 保证卷积运算的结果的确定性
        torch.backends.cudnn.deterministic = True
        # 选择固定卷积算法确保，确保预测结果的一致性
        torch.backends.cudnn.benchmark = False

    def start(self):

        # 创建存储模型参数文件夹
        Fine_tuning_dir = 'Fine_tuning'
        self.model_path = mkdir_train(route=self.route, path=Fine_tuning_dir)

        # 1、定义超参数
        BATCH_SIZE = 20
        DEVICE = torch.device("cuda" if torch.cuda.is_available()else "cpu")  # 训练数据集的轮次
        EPOCHS = 60
        classes_num = 16  # 数据集的类别数

        # 2、构建transforms， 对图像做处理
        transform = transforms.Compose([
            transforms.Resize((64, 64)),
            transforms.Grayscale(num_output_channels=3),  # 将图像转换为灰度图
            transforms.ToTensor(),  # 将图片转换成tensor
            transforms.Normalize((0.1307,), (0.3081,))  # 正则化：降低模型复杂度，防止过拟合
        ])

        # 3、加载模型
        model = models.resnet50(pretrained=True)
        model.to(DEVICE)

        # 修改全连接 ---- 将原本的10类的参数加过来
        num_ftrs = model.fc.in_features  # 获取第二层全连接输入的神经元数量
        model.fc = nn.Linear(num_ftrs, 10).to(DEVICE)

        # 4、数据加载
        ROOT = os.path.join(self.route, self.data_set)
        train_set = datasets.ImageFolder(root=os.path.join(ROOT, 'train'), transform=transform)
        test_set = datasets.ImageFolder(root=os.path.join(ROOT, 'test'), transform=transform)
        train_loader = DataLoader(train_set, batch_size=BATCH_SIZE, shuffle=True)
        test_loader = DataLoader(test_set, batch_size=BATCH_SIZE, shuffle=True)

        # 5、优化器定义
        optimizer = optim.Adam(model.parameters(), lr=0.001, betas=(0.9, 0.999), eps=1e-8, weight_decay=0)   # 定义优化器
        scheduler = ReduceLROnPlateau(optimizer, factor=0.1, patience=5, verbose=False, mode='min')

        checkpoint = torch.load(resnet_path)
        model.load_state_dict(checkpoint['model_dict'])

        # 再次修改全连接 ---- 修改成16类，进行训练
        num_ftrs = model.fc.in_features  # 获取第二层全连接输入的神经元数量
        model.fc = nn.Linear(num_ftrs, classes_num).to(DEVICE)

        # 随机初始化
        for i in model.modules():
            # 卷积权重
            if isinstance(i, nn.Conv2d):
                # 如果卷积的权重接到relu函数，就按照kaiming这个算法初始化该参数
                nn.init.kaiming_normal_(i.weight, nonlinearity='relu')
                # 判断偏置不为空时（有时候会为空，不过很少）
                if i.bias is not None:
                    # 让该偏置为等于0
                    nn.init.constant_(i.bias, 0)
            # 全连接权重
            elif isinstance(i, nn.Linear):
                # 按照均值为0，方差为1进行初始化（也可以用kaiming初始化）  ×
                nn.init.normal_(i.weight, 0, 0.01)  # 0 ---- 均值， 0.01 ---- 方差
                if i.bias is not None:
                    nn.init.constant_(i.bias, 0)

        # 6、用循环调用方法
        for epoch in range(1, EPOCHS + 1):
            self.train_model(model, DEVICE, train_loader, optimizer, epoch)
            self.best_acc, self.best_epoch = self.test_model(model, DEVICE, test_loader, optimizer, scheduler, epoch)

        print(f"模型准确率高达{self.best_acc}, 为第Fine_tuning_epoch-{self.best_epoch}.pth")


if __name__ == '__main__':
    root = Tk()
    root.geometry('1200x600+200+100')
    app = Application(master=root)
    root.mainloop()

