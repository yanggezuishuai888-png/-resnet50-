from tkinter import *
from tkinter.filedialog import *
# 文档创建
import spire.doc as doc
import math
import os
import sys


# 获取资源文件路径的函数
def resource_path(relative_path):
    """ 处理打包后的路径问题 """
    if hasattr(sys, '_MEIPASS'):
        # 如果是打包后的可执行文件，资源会在_MEIPASS路径中
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# 使用资源文件
frame_path = resource_path('frame.png')
data_frame_path = resource_path('data_frame.docx')


home_dir = ''  # 用户的主文件夹
route = ''  # 试卷的总处理文件夹
model_path = ''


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

    # ****************** 文档创建构造器 ***********************
    def createWidet(self):
        # 打开主目录
        Button(self, text='请选择试卷识别主目录', command=self.home_directory, font=('宋体', 16)).grid(row=0, column=0, columnspan=2, pady=(30, 20))

        # 定义选择题读取
        self.select_label = Label(self, text='选择题数量', font=('宋体', 16))
        self.select_label.grid(row=1, column=0, pady=(20, 15))  # 设置与上面组件相隔40（加上上面设置的）与下面组件相隔35.下面的都是35

        self.select_number = StringVar()  # 定义接收选择题变量
        self.select_entry = Entry(self, textvariable=self.select_number)
        self.select_entry.grid(row=1, column=1, pady=(20, 15))

        # 定义判断题读取
        self.determine_label = Label(self, text='判断题数量', font=('宋体', 16))
        self.determine_label.grid(row=2, column=0, pady=(15, 15))

        self.determine_number = StringVar()  # 判断题接收变量
        self.determine_entry = Entry(self, textvariable=self.determine_number)
        self.determine_entry.grid(row=2, column=1, pady=(15, 15))

        # 定义大题读取
        self.subjectivity_label = Label(self, text='大题数量', font=('宋体', 16))
        self.subjectivity_label.grid(row=3, column=0, pady=(15, 15))

        self.subjectivity_number = StringVar()  # 大题接收变量
        self.subjectivity_entry = Entry(self, textvariable=self.subjectivity_number)
        self.subjectivity_entry.grid(row=3, column=1, pady=(15, 15))

        Button(self, text='点击选择答题卡标题', command=self.topic, font=('宋体', 16)).grid(row=4, column=0, columnspan=2, pady=(20, 15))

    def topic(self):
        # 1.考试名称
        # 2.考试科目类型
        # 3.满分
        # 4.考试时间（分钟）
        # 清空所有组件
        for widget in self.winfo_children():
            widget.destroy()

        # 考试名称
        Label(self, text='考试名称', font=('宋体', 16)).grid(row=0, column=1, pady=(20, 15))
        self.exam_name = StringVar()
        Entry(self, textvariable=self.exam_name).grid(row=0, column=2,  pady=(10, 15))

        # 考试科目类型
        Label(self, text='科目名称', font=('宋体', 16)).grid(row=1, column=1, pady=(10, 15))
        self.subject_type = StringVar()
        Entry(self, textvariable=self.subject_type).grid(row=1, column=2,  pady=(10, 15))

        # 满分分数
        Label(self, text='满分分数', font=('宋体', 16)).grid(row=2, column=1, pady=(10, 15))
        self.full_marks = StringVar()
        Entry(self, textvariable=self.full_marks).grid(row=2, column=2, pady=(10, 15))

        # 考试时间（分钟）
        Label(self, text='考试时间(分钟)', font=('宋体', 16)).grid(row=3, column=1, pady=(10, 15))
        self.exam_time = StringVar()
        Entry(self, textvariable=self.exam_time).grid(row=3, column=2, pady=(10, 15))

        # 进行文档创建并打开
        Button(self, text='生成答题卡', command=self.doc_creating, font=('宋体', 16)).grid(row=4, column=1, columnspan=2, pady=(20, 15))

        self.illustrate_label = Label(self, text='温馨提示:生成答题卡后会默认\n打开答题卡和数据集框文档\n您需要分别将其进行打印', font=('黑体', 16))
        self.illustrate_label.grid(row=5, column=1, columnspan=2, pady=(15, 15))

    # 打开主目录函数
    def home_directory(self):
        self.directory = askdirectory(title='上传主目录', initialdir='E:/')  # 打开文件夹
        # print(self.directory)  # 主目录路径
        global home_dir
        home_dir = self.directory

    # 创建文档
    def doc_creating(self):
        # 将字符串转化为整数
        self.select_number = int(self.select_number.get())
        self.determine_number = int(self.determine_number.get())
        self.subjectivity_number = int(self.subjectivity_number.get())

        # 将标题那些转换为可用对象
        self.exam_name = self.exam_name.get()
        self.subject_type = self.subject_type.get()
        self.full_marks = self.full_marks.get()
        self.exam_time = self.exam_time.get()

        # 创建文档
        answer_sheet(route=home_dir, select_number=self.select_number,
                     determine_number=self.determine_number, subjectivity_number=self.subjectivity_number,
                     exam_name=self.exam_name, subject_type=self.subject_type,
                     full_marks=self.full_marks, exam_time=self.exam_time)  # 答题卡文档

        # 打开文档
        os.startfile(os.path.join(home_dir, 'answer_sheet.docx'))  # 打开答题卡文档
        os.startfile(data_frame_path)  # 打开数据集框文档

        # 关闭tk窗口
        self.master.destroy()


# 文档定义函数
def answer_sheet(route, select_number, determine_number, subjectivity_number, exam_name, subject_type, full_marks, exam_time):
    # ***************** 布置页面 **************************
    # 创建文档对象
    document = doc.Document()
    cm = 28.35  # 单位转化，28.35 ---- 1cm
    start = 138  # 第一个框距离顶部的距离
    frame_frame = 8  # 定义大框与大框间距
    empty_check_2 = '  '  # 定义2个空格数
    empty_check_3 = '   '  # 定义3个空格数
    # 添加一个section（节）
    section = document.AddSection()
    # 添加段落
    paragraph1 = section.AddParagraph()
    # 添加分页符
    paragraph1.AppendBreak(doc.BreakType.PageBreak)
    # 设置页边距
    section.PageSetup.Margins.Top = 42.4  # 顶部距离
    section.PageSetup.Margins.Bottom = 0  # 底部距离
    section.PageSetup.Margins.Left = 21.508  # 左距离
    section.PageSetup.Margins.Right = 21.508  # 右距离

    # **************** 在第二页制作答题卡制作 ********************
    # 创建框
    frame = []
    for i in range(100):
        picture_fraction_i = doc.DocPicture(document)  # 创建图片对象
        picture_fraction_i.LoadImage(frame_path)  # 加载图片文件
        picture_fraction_i.Width = cm  # 设置图片宽度
        picture_fraction_i.Height = cm  # 设置图片高度
        frame.append(picture_fraction_i)  # 将图片对象加到列表

    # 设置宋体
    style_verdana_4 = doc.ParagraphStyle(document)  # 创建新字体（段落）样式
    style_verdana_4.Name = 'Verdana'  # 设置字体样式名称
    style_verdana_4.CharacterFormat.Bold = True  # 加粗
    style_verdana_4.CharacterFormat.FontName = '宋体'  # 设置字体样式
    style_verdana_4.CharacterFormat.FontSize = 14
    document.Styles.Add(style_verdana_4)  # 将创建的样式添加到文本的样式集合中

    # 设置黑体
    style_blackbody_4 = doc.ParagraphStyle(document)  # 创建新字体（段落）样式
    style_blackbody_4.Name = 'blackbody'  # 设置字体样式名称
    style_blackbody_4.CharacterFormat.Bold = True  # 加粗
    style_blackbody_4.CharacterFormat.FontName = '黑体'
    style_blackbody_4.CharacterFormat.FontSize = 14
    document.Styles.Add(style_blackbody_4)  # 将创建的样式添加到文本的样式集合中

    # 设置宋体三号
    style_verdana_3 = doc.ParagraphStyle(document)  # 创建新字体（段落）样式
    style_verdana_3.Name = 'Verdana_3'  # 设置字体样式名称
    style_verdana_3.CharacterFormat.Bold = True  # 加粗
    style_verdana_3.CharacterFormat.FontName = '宋体'
    style_verdana_3.CharacterFormat.FontSize = 15
    document.Styles.Add(style_verdana_3)  # 将创建的样式添加到文本的样式集合中

    # ******************** 开头的文字 ***********************
    # 添加段落
    paragraph2 = section.AddParagraph()
    paragraph2.AppendText(exam_name)  # 添加字
    paragraph2.ApplyStyle(style_verdana_3.Name)  # 应用字体
    paragraph2.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 设置为居中

    paragraph3 = section.AddParagraph()
    paragraph3.AppendText(subject_type + ' 答题卡')
    paragraph3.ApplyStyle(style_blackbody_4.Name)
    paragraph3.Format.HorizontalAlignment = doc.HorizontalAlignment.Center

    paragraph4 = section.AddParagraph()
    paragraph4.AppendText('满分' + full_marks + ' 考试时间' + exam_time + '分钟')
    paragraph4.ApplyStyle(style_verdana_3.Name)
    paragraph4.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    _ = section.AddParagraph().AppendText('.')  # 这里用个小东西空一行，这样判断题放5行也不会到下一页
    _.CharacterFormat.FontSize = 1

    #   设置填写内容
    paragraph5_fill_in = section.AddParagraph()
    paragraph5_fill_in.ApplyStyle(style_verdana_4.Name)  # 应用上面的字体
    paragraph5_fill_in.AppendText('学校:')
    paragraph_fill_in_underline = paragraph5_fill_in.AppendText('\t\t \t\t\t')  # 通过制表符占位显示下划线
    paragraph_fill_in_underline.CharacterFormat.UnderlineStyle = doc.UnderlineStyle.Single  # 应用下划线
    paragraph5_fill_in.AppendText('  ')

    paragraph5_fill_in.AppendText('姓名:')
    paragraph_fill_in_underline = paragraph5_fill_in.AppendText('\t\t\t\t')  # 对添加的文本用下划线，先加制表符
    paragraph_fill_in_underline.CharacterFormat.UnderlineStyle = doc.UnderlineStyle.Single  # 应用下划线
    paragraph5_fill_in.AppendText('  ')

    paragraph5_fill_in.AppendText('学号:')  # 添加文本
    paragraph5_fill_in.AppendText('   ')
    paragraph5_fill_in.ChildObjects.Add(frame[90])
    paragraph5_fill_in.AppendText('   ')
    paragraph5_fill_in.ChildObjects.Add(frame[91])
    paragraph_fill_in_underline.CharacterFormat.UnderlineStyle = doc.UnderlineStyle.Single  # 应用下划线

    # ******************** 设置分数栏 **********************
    fraction_go = math.ceil(subjectivity_number / 4)  # 计算行数。math.ceil()是向上取整，是防止最后一行不满，但框大小仍需要开到下面
    frame_column = 1.08 + fraction_go * 1.78  # 框的高度
    paragraph_column = section.AddParagraph()  # 建段落
    textBox_column = paragraph_column.AppendTextBox(cm * 19.44, cm * frame_column)
    textBox_column.TextWrappingStyle = doc.TextWrappingStyle.Square  # 设置文本框环绕方式为环绕文字
    textBox_column.Format.VerticalOrigin = doc.VerticalOrigin.Page  # 基于页面进行垂直位置调整
    textBox_column.Format.VerticalPosition = start  # 设置框距离顶部距离
    textBox_column.Format.LineWidth = 1.0
    paragraph_column.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    textBox_fraction_paragraph_1 = textBox_column.Body.AddParagraph()
    textBox_fraction_paragraph_1.AppendText('分数栏')
    textBox_fraction_paragraph_1.ApplyStyle(style_blackbody_4.Name)
    textBox_fraction_paragraph_1.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    textBox_fraction_paragraph_2 = textBox_column.Body.AddParagraph()
    textBox_fraction_paragraph_2.ApplyStyle(style_verdana_4)
    textBox_fraction_paragraph_2.AppendText('\n')

    count = select_number + determine_number + 1  # 框的数量要在选择题和判断题的基础上
    n = 1  # n 是换行的根据
    for i in range(select_number + determine_number + 1,
                   select_number + determine_number + subjectivity_number + 1):  # 前面加1是为了从判断题和选择题那里接下去，后面加一是为了能到右边的数
        if n == 5 or i == select_number + determine_number + 1:  # 当需要换行或者是第一个的时候就执行下面操作
            n = 1
            if i == select_number + determine_number + 1:  # 是第一个的时候不执行换行
                pass
            else:
                textBox_fraction_paragraph_2.AppendText('\n\n')
            textBox_fraction_paragraph_2.AppendText(f'{empty_check_2}{i}.{empty_check_2}')  # 第一列的空格
        else:
            textBox_fraction_paragraph_2.AppendText(f'{empty_check_3}{i}.{empty_check_2}')  # 其他列的空格
        textBox_fraction_paragraph_2.ChildObjects.Add(frame[count])
        count += 1
        textBox_fraction_paragraph_2.AppendText(f'{empty_check_3}')
        textBox_fraction_paragraph_2.ChildObjects.Add(frame[count])
        count += 1  # 放一框就加1
        n += 1  # 放一个框就加一
    n = 1  # 重新赋值为1，让下面的框使用

    # ************************ 设置选择题 *****************************
    # 设置框高度：
    select_go = math.ceil(select_number / 6)  # 向上取整
    frame_fraction = 1.75 + select_go * 1.78  # 框高度
    # 分数栏文本框：高：3.27，宽：19.44
    paragraph_fraction = section.AddParagraph()  # 3.27
    textBox_fraction = paragraph_fraction.AppendTextBox(cm * 19.44, cm * frame_fraction)  # 设置宽度、高度
    textBox_fraction.TextWrappingStyle = doc.TextWrappingStyle.Square  # 设置文本框环绕方式为环绕文字
    textBox_fraction.Format.VerticalOrigin = doc.VerticalOrigin.Page  # 基于页面进行垂直位置调整
    textBox_fraction.Format.VerticalPosition = start + cm * frame_column + frame_frame  # 设置框距离顶部距离
    textBox_fraction.Format.LineWidth = 1.0
    paragraph_fraction.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    # 命名：第一个框，第一个段落
    textBox_fraction_paragraph_1 = textBox_fraction.Body.AddParagraph()  # 文本框第一个段落（‘分数栏’）
    textBox_fraction_paragraph_1.AppendText('第Ⅰ卷 选择题')
    textBox_fraction_paragraph_1.ApplyStyle(style_blackbody_4.Name)
    textBox_fraction_paragraph_1.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    textBox_fraction_paragraph_2 = textBox_fraction.Body.AddParagraph()  # 文本框第一个段落（‘分数栏’）
    textBox_fraction_paragraph_2.AppendText('一、单项选择题（共24题；每小题2分，共44分）')
    textBox_fraction_paragraph_2.ApplyStyle(style_verdana_4.Name)  # 应用上面的字体

    for i in range(1, select_number + 1):
        # 需要n=7或者是第一个时就得换行
        if n == 7 or i == 1:
            n = 1
            textBox_fraction_paragraph_2.AppendText('\n\n')
        if i < 10:
            textBox_fraction_paragraph_2.AppendText(f'{empty_check_3}{i}.{empty_check_3}')  # 注意这里有两个额外的空格
            textBox_fraction_paragraph_2.ChildObjects.Add(frame[i])
        else:
            textBox_fraction_paragraph_2.AppendText(f'{empty_check_3}{i}.{empty_check_2}')  # 其他情况下，执行默认操作
            textBox_fraction_paragraph_2.ChildObjects.Add(frame[i])
        n += 1
    n = 1
    # ************************ 设置判断题 *****************************
    determine_go = math.ceil(determine_number / 6)
    frame_determine = 1.75 + determine_go * 1.78
    # frame_determine = 7.09
    # 分数栏文本框：高：3.27，宽：19.44
    paragraph_determine = section.AddParagraph()  # 3.27
    textBox_determine = paragraph_determine.AppendTextBox(cm * 19.44, cm * frame_determine)
    textBox_determine.TextWrappingStyle = doc.TextWrappingStyle.Square  # 设置文本框环绕方式为环绕文字
    textBox_determine.Format.VerticalOrigin = doc.VerticalOrigin.Page  # 基于页面进行垂直位置调整
    textBox_determine.Format.VerticalPosition = (start + cm * frame_column +
                                                 cm * frame_fraction + frame_frame * 2)  # 设置框距离顶部距离
    textBox_determine.Format.LineWidth = 1.0  # 设置空粗细
    paragraph_determine.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    textBox_determine_paragraph_1 = textBox_determine.Body.AddParagraph()  # 文本框第一个段落（‘分数栏’）
    textBox_determine_paragraph_1.AppendText('第Ⅱ卷 判断题')
    textBox_determine_paragraph_1.ApplyStyle(style_blackbody_4.Name)
    textBox_determine_paragraph_1.Format.HorizontalAlignment = doc.HorizontalAlignment.Center  # 居中

    textBox_determine_paragraph_2 = textBox_determine.Body.AddParagraph()  # 文本框第一个段落（‘分数栏’）
    textBox_determine_paragraph_2.AppendText('二、判断题（共24题；每小题2分，共44分）')
    textBox_determine_paragraph_2.ApplyStyle(style_verdana_4.Name)  # 应用上面的字体

    for i in range(select_number + 1, select_number + determine_number + 1):
        # n = 7或者是第一个时就得换行
        if n == 7 or i == select_number + 1:
            n = 1
            textBox_determine_paragraph_2.AppendText('\n\n')
        textBox_determine_paragraph_2.AppendText(f'{empty_check_3}{i}.{empty_check_2}')  # 数字前面空3个，数字后面空两格
        textBox_determine_paragraph_2.ChildObjects.Add(frame[i])
        n += 1

    # 保存文件
    document.SaveToFile(os.path.join(route, 'answer_sheet.docx'), doc.FileFormat.Docx)
    print('1、********************  文档创建成功  ********************')
    # 关闭文件并释放内存
    document.Close()
    document.Dispose()


if __name__ == '__main__':
    root = Tk()
    root.geometry('800x500+300+100')
    app = Application(master=root)
    root.mainloop()
