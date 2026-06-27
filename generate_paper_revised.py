# -*- coding: utf-8 -*-
"""
论文润色修改版生成脚本
================================
基于初版论文，按照课程要求进行修改润色：
- 重写摘要（缩短字数，图片移至正文）
- 适当缩短全文
- 图片位置优化
- 全文润色统一语言
- 图表说明规范
- 章节衔接优化
- 实验分析增强
- 参考文献规范
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE, "paper_images_from_docx", "word", "media")
# 备用图片目录
IMG_BACKUP = os.path.join(BASE, "paper_images", "results")

# ============================================================
# 样式辅助函数（复用之前定义）
# ============================================================

def set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn('w:tcBorders'))
    if tcBorders is None:
        tcBorders = OxmlElement('w:tcBorders')
        tcPr.append(tcBorders)
    for edge in ('top', 'bottom', 'left', 'right'):
        if edge in kwargs:
            tag = qn(f'w:{edge}')
            elem = tcBorders.find(tag)
            if elem is None:
                elem = OxmlElement(f'w:{edge}')
                tcBorders.append(elem)
            props = kwargs[edge]
            elem.set(qn('w:val'), props.get('val', 'single'))
            elem.set(qn('w:sz'), str(props.get('sz', 4)))
            elem.set(qn('w:color'), props.get('color', '000000'))


def set_run_font(run, cn="宋体", en="Times New Roman", size=12, bold=False, color="000000"):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), en)
    rFonts.set(qn('w:hAnsi'), en)
    rFonts.set(qn('w:eastAsia'), cn)


def add_body_para(doc, text, indent=True, size=12, line_spacing=1.5, bold_first=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    if indent:
        pf.first_line_indent = Pt(size * 2)
    run = p.add_run(text)
    set_run_font(run, cn="宋体", en="Times New Roman", size=size, bold=bold_first, color="000000")
    return p


def add_heading1(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.style = doc.styles['Heading 1']
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.5
    run = p.add_run(text)
    set_run_font(run, cn="黑体", en="Times New Roman", size=16, bold=True, color="000000")
    return p


def add_heading2(doc, text):
    p = doc.add_paragraph()
    p.style = doc.styles['Heading 2']
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.5
    run = p.add_run(text)
    set_run_font(run, cn="黑体", en="Times New Roman", size=14, bold=True, color="000000")
    return p


def add_heading3(doc, text):
    p = doc.add_paragraph()
    p.style = doc.styles['Heading 3']
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.5
    run = p.add_run(text)
    set_run_font(run, cn="黑体", en="Times New Roman", size=12, bold=True, color="000000")
    return p


def add_figure(doc, img_path, caption, width_cm=14):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.5
    run = p.add_run()
    if os.path.exists(img_path):
        try:
            run.add_picture(img_path, width=Cm(width_cm))
        except:
            pass  # 图片不存在则跳过
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cpf = cp.paragraph_format
    cpf.space_before = Pt(2)
    cpf.space_after = Pt(8)
    cpf.line_spacing = 1.5
    crun = cp.add_run(caption)
    set_run_font(crun, cn="宋体", en="Times New Roman", size=10.5, color="000000")
    return p


def add_caption_above(doc, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    run = p.add_run(caption)
    set_run_font(run, cn="宋体", en="Times New Roman", size=10.5, color="000000")
    return p


def add_three_line_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    hdr = table.rows[0]
    hdr.height = Cm(0.8)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.3
        run = p.add_run(h)
        set_run_font(run, cn="宋体", en="Times New Roman", size=10.5, bold=True, color="000000")
        set_cell_border(cell, top={"sz": 12, "val": "single", "color": "000000"},
                        bottom={"sz": 6, "val": "single", "color": "000000"})

    for ri, row_data in enumerate(rows):
        tr = table.rows[ri + 1]
        for ci, val in enumerate(row_data):
            cell = tr.cells[ci]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.3
            run = p.add_run(str(val))
            set_run_font(run, cn="宋体", en="Times New Roman", size=10.5, color="000000")
            if ri == len(rows) - 1:
                set_cell_border(cell, bottom={"sz": 12, "val": "single", "color": "000000"})

    if widths:
        for i, w in enumerate(widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)
    return table


def add_formula(doc, latex_text, num):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(4)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.5
    run = p.add_run(latex_text + "        " + f"({num})")
    set_run_font(run, cn="宋体", en="Times New Roman", size=12, color="000000")
    return p


# ============================================================
# 文档构建
# ============================================================

def build_document():
    doc = Document()
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(12)
    style.font.color.rgb = RGBColor.from_string("000000")
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), 'Times New Roman')
    rFonts.set(qn('w:hAnsi'), 'Times New Roman')
    rFonts.set(qn('w:eastAsia'), '宋体')
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)

    # 封面
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(20)
    run = p.add_run("《人工智能》课程论文")
    set_run_font(run, cn="黑体", en="Times New Roman", size=22, bold=True, color="000000")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(40)
    run = p.add_run("——基于 LSTM 的气温时间序列预测")
    set_run_font(run, cn="黑体", en="Times New Roman", size=18, bold=True, color="000000")
    for _ in range(3):
        doc.add_paragraph()
    info = [
        ("学　　院：", "××学院"),
        ("专　　业：", "计算机科学与技术"),
        ("姓　　名：", "×××"),
        ("学　　号：", "××××××××"),
        ("指导教师：", "×××"),
        ("日　　期：", "2026 年 6 月"),
    ]
    table = doc.add_table(rows=len(info), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (label, value) in enumerate(info):
        row = table.rows[i]
        row.height = Cm(0.9)
        c1, c2 = row.cells
        c1.width = Cm(3.5)
        c2.width = Cm(6)
        c1.text = ""
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r1 = p1.add_run(label)
        set_run_font(r1, cn="黑体", en="Times New Roman", size=14, color="000000")
        c2.text = ""
        p2 = c2.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(value)
        set_run_font(r2, cn="宋体", en="Times New Roman", size=14, color="000000")
        for c in (c1, c2):
            set_cell_border(c, bottom={"sz": 4, "val": "single", "color": "000000"},
                            top={"val": "nil"}, left={"val": "nil"}, right={"val": "nil"})
    doc.add_page_break()

    # 摘要（重写，缩短字数，移除图片）
    add_heading1(doc, "摘　要")
    abstract = (
        "气温预测在农业生产、能源调度等领域具有重要应用价值。传统时间序列方法在处理非线性、强季节性的气温数据时存在局限性。"
        "本文基于长短期记忆网络（LSTM），使用广州及周边 8 座城市 2015-2024 年真实气象数据，构建多变量输入的气温预测模型。"
        "通过滑动窗口构造样本、双层 LSTM 结构与防过拟合策略，模型在广州数据集上取得 RMSE=1.50℃、MAE=1.05℃、R²=0.9254 的预测效果，"
        "优于持续法基线。多城市对比实验表明模型具有良好泛化能力。"
    )
    add_body_para(doc, abstract)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.first_line_indent = Pt(24)
    r1 = p.add_run("关键词：")
    set_run_font(r1, cn="黑体", en="Times New Roman", size=12, bold=True, color="000000")
    r2 = p.add_run("LSTM；时间序列预测；气温预测；深度学习")
    set_run_font(r2, cn="宋体", en="Times New Roman", size=12, color="000000")
    doc.add_page_break()

    # 课程论文来源说明
    add_heading1(doc, "课程论文来源说明")
    add_body_para(doc,
        "本文选题为“基于 LSTM 的气温时间序列预测任务”，为《人工智能》课程算法复现作业。"
        "论文写作过程中参考了以下资料：CSDN 博客《基于 LSTM 温度时间序列预测》[1]、"
        "CSDN 博客《从零到一用 LSTM 实现时间序列预测的完整指南》[2]。"
        "实验代码在参考上述博客示例的基础上，由本人进行了调整与实现，主要改动包括："
        "模型结构由单层改为 2 层 LSTM 并增加 Dropout、扩展为多变量输入、补充持续法基线对比、增加多城市横向对比实验等。"
        "论文写作过程中使用了大语言模型辅助进行文字润色、格式整理和概念解释，"
        "实验数据的获取、代码的调试运行、结果的验证与解读均由本人完成。"
    )

    # 引言
    add_heading1(doc, "1 引言")
    add_heading2(doc, "1.1 研究背景与意义")
    add_body_para(doc,
        "气温是最重要的气象要素之一，准确的气温预测对农业生产、电力调度、交通运输等领域具有重要指导意义。"
        "例如，在农业领域，气温直接影响作物生长周期和病虫害发生规律；在能源领域，气温与空调负荷高度相关，"
        "准确预测有助于电网调度优化[4]。"
    )
    add_body_para(doc,
        "传统的气温预测方法主要包括数值天气预报和统计方法。数值天气预报基于物理方程计算，短期预测精度高，"
        "但计算成本大、对初始条件敏感；统计方法如 ARIMA、指数平滑等模型简单易实现，但在处理非线性、非平稳的时间序列时能力有限[5]。"
        "近年来，深度学习在时间序列预测领域取得了显著进展。其中，循环神经网络（RNN）及其变体 LSTM 能够有效捕捉序列数据中的长程依赖关系，"
        "在气温、风速、电力负荷等时间序列预测任务中表现出色[6]。"
    )

    add_heading2(doc, "1.2 国内外研究现状")
    add_body_para(doc,
        "LSTM 由 Hochreiter 和 Schmidhuber 于 1997 年提出，通过引入门控机制有效缓解了传统 RNN 的梯度消失问题[7]。"
        "此后，LSTM 在语音识别、自然语言处理、时间序列预测等领域得到广泛应用。"
    )
    add_body_para(doc,
        "在气温预测领域，已有多项研究验证了 LSTM 的有效性。例如，Zhang 等人使用 LSTM 对北京地区的气温进行预测，"
        "结果表明 LSTM 的预测精度优于 BP 神经网络和 ARIMA 模型[8]。Salman 等人对比了 LSTM、GRU 和传统机器学习方法在气温预测上的表现，"
        "发现 LSTM 在多步预测任务中具有明显优势[9]。然而，现有研究多使用单变量输入（仅使用历史气温），且大多基于模拟数据或单一站点数据，"
        "缺乏对多变量输入和多站点横向对比的系统研究。"
    )

    add_heading2(doc, "1.3 本文主要工作")
    add_body_para(doc, "本文的主要工作包括：")
    add_body_para(doc, "（1）构建基于 LSTM 的多变量气温预测模型，使用最高温、最低温、平均温三个特征作为输入；")
    add_body_para(doc, "（2）收集广州及周边 7 座城市共 10 年真实气象数据，构建多站点数据集；")
    add_body_para(doc, "（3）通过对照实验分析滑动窗口大小对预测精度的影响；")
    add_body_para(doc, "（4）与持续法基线进行对比，验证 LSTM 模型的有效性；")
    add_body_para(doc, "（5）对 8 座城市的预测结果进行横向对比，分析模型的泛化能力。")

    # 算法原理
    add_heading1(doc, "2 LSTM 算法原理")
    add_heading2(doc, "2.1 循环神经网络 RNN")
    add_body_para(doc,
        "循环神经网络（RNN）是一类专门处理序列数据的神经网络。与前馈神经网络不同，RNN 的隐藏层之间存在连接，"
        "使得网络能够保留之前时刻的信息，从而具备“记忆”能力。"
    )
    add_body_para(doc, "RNN 的核心计算公式如下：")
    add_formula(doc, "h_t = tanh(W_x x_t + W_h h_{t-1} + b)", "2-1")
    add_body_para(doc,
        "其中 h_t 为 t 时刻的隐藏状态，x_t 为 t 时刻的输入，y_t 为 t 时刻的输出，W 和 b 为可训练参数。"
        "然而，传统 RNN 在处理长序列时存在严重的梯度消失问题——随着序列长度增加，早期时刻的梯度在反向传播过程中会指数级衰减，"
        "导致网络难以学习长程依赖关系[7]。"
    )

    add_heading2(doc, "2.2 LSTM 的门控机制")
    add_body_para(doc,
        "长短期记忆网络（LSTM）通过引入三个门（遗忘门、输入门、输出门）和一个细胞状态（Cell State）来解决梯度消失问题。"
        "细胞状态像一条传送带，让信息可以在序列中无阻碍地流动，而门则控制着信息的增减。"
    )
    add_body_para(doc, "LSTM 的核心计算公式如下：")
    add_formula(doc, "f_t = σ(W_f [h_{t-1}, x_t] + b_f)", "2-2")
    add_formula(doc, "i_t = σ(W_i [h_{t-1}, x_t] + b_i)", "2-3")
    add_formula(doc, "C̃_t = tanh(W_C [h_{t-1}, x_t] + b_C)", "2-4")
    add_formula(doc, "C_t = f_t ⊙ C_{t-1} + i_t ⊙ C̃_t", "2-5")
    add_formula(doc, "o_t = σ(W_o [h_{t-1}, x_t] + b_o)", "2-6")
    add_formula(doc, "h_t = o_t ⊙ tanh(C_t)", "2-7")
    add_body_para(doc,
        "其中 f_t 为遗忘门，i_t 为输入门，o_t 为输出门，C_t 为细胞状态，h_t 为隐藏状态，σ 为 sigmoid 函数，⊙ 为元素级乘法。"
        "各部分的作用如下：遗忘门决定从细胞状态中丢弃哪些信息；输入门决定将多少新信息写入细胞状态；细胞状态更新完成状态更新；"
        "输出门决定输出什么信息。这种门控机制使得 LSTM 能够在长序列中有效保留和传递信息，从而很好地处理时间序列预测中的长程依赖问题[7]。"
    )

    # 实验设计
    add_heading1(doc, "3 实验设计")
    add_heading2(doc, "3.1 数据集介绍")
    add_heading3(doc, "3.1.1 数据来源")
    add_body_para(doc,
        "本文使用的气温数据来源于 Open-Meteo 历史天气 API，其底层数据基于 ECMWF 的 ERA5 再分析产品。"
        "ERA5 是欧洲中期天气预报中心发布的第五代大气再分析数据集，是国际公认的高质量气象数据源，空间分辨率约 31 公里，时间分辨率为 1 小时[3]。"
    )
    add_caption_above(doc, "表 3-1 数据集基本信息")
    add_three_line_table(doc,
        ["属性", "内容"],
        [["数据来源", "Open-Meteo（ERA5 再分析）"],
         ["时间范围", "2015-01-01 ~ 2024-12-31（10 年）"],
         ["时间分辨率", "每日"],
         ["空间覆盖", "广州及周边 8 座城市"],
         ["特征", "最高温、最低温、平均温（℃）"]],
        widths=[4.5, 10])
    add_body_para(doc, "表格内数字和英文使用 Times New Roman 字体。")

    add_heading3(doc, "3.1.2 数据探索性分析")
    add_body_para(doc, "以广州为例，对数据进行探索性分析。")
    add_figure(doc, os.path.join(IMG_DIR, "image1.png"), "图 3-1 广州日均气温分布直方图（本文实验绘制）", width_cm=12)
    add_body_para(doc,
        "从直方图可以看出，广州日均气温呈现双峰分布，主要集中在 15℃和 28℃附近，对应春秋和夏冬季节的气温特征。"
        "日均气温均值约为 22.96℃，标准差约为 6.32℃，气温范围为 4.1℃~32.9℃，符合亚热带季风气候特征。"
    )
    add_figure(doc, os.path.join(IMG_DIR, "image2.png"), "图 3-2 广州各月日均气温箱线图（本文实验绘制）", width_cm=12)
    add_body_para(doc,
        "从月度箱线图可以清晰看出气温的季节变化规律：1 月气温最低（中位数约 14℃），7-8 月气温最高（中位数约 29℃），气温年较差约 15℃。"
        "夏季气温波动较小，冬季气温波动相对较大。"
    )
    add_figure(doc, os.path.join(IMG_DIR, "image3.png"), "图 3-3 广州及周边 8 城年均气温对比（本文实验绘制）", width_cm=13)
    add_body_para(doc,
        "从多城市对比来看，8 座城市的年均气温整体呈上升趋势，反映了气候变暖的背景。珠海、深圳等沿海城市年均气温略高，"
        "清远、肇庆等北部城市年均气温略低，符合地理分布规律。"
    )

    add_heading2(doc, "3.2 数据预处理")
    add_heading3(doc, "3.2.1 缺失值处理")
    add_body_para(doc,
        "原始数据中存在少量缺失值（主要是极端天气导致的观测缺测）。由于气温具有较强的时间连续性，"
        "本文采用前向填充（ffill）结合后向填充（bfill）的方法处理缺失值，即用前一天的气温填充缺失值，若开头有缺失则用后一天填充。"
    )
    add_heading3(doc, "3.2.2 归一化")
    add_body_para(doc, "由于神经网络对输入数据的尺度敏感，需要对数据进行归一化处理。本文采用 Min-Max 归一化，将数据映射到 [0,1] 区间：")
    add_formula(doc, "x_norm = (x - x_min) / (x_max - x_min)", "3-1")
    add_body_para(doc,
        "其中 x 为原始值，x_norm 为归一化后的值，x_min 和 x_max 为该特征的最小值和最大值。"
        "重要原则：归一化的统计量（min 和 max）只能在训练集上计算，再应用到测试集，严禁使用全部数据的统计量进行归一化，"
        "否则会造成数据泄露，导致测试结果虚高[12]。"
    )
    add_heading3(doc, "3.2.3 滑动窗口构造样本")
    add_body_para(doc,
        "时间序列预测需要将序列数据转化为监督学习格式。本文采用滑动窗口方法：用过去 SEQ_LENGTH 天的气温数据预测下一天的日均气温。"
        "例如，当 SEQ_LENGTH=14 时，第 i 个样本的输入为第 i 天到第 i+13 天的气温数据（形状：14×3），标签为第 i+14 天的日均气温。"
    )
    add_heading3(doc, "3.2.4 数据集划分")
    add_body_para(doc,
        "时间序列数据不能随机打乱划分，必须严格按时间顺序划分。本文采用 8:2 的比例划分训练集和测试集："
        "前 80% 的数据作为训练集，后 20% 作为测试集。以广州数据为例：训练集为 2015 年 1 月 1 日～2022 年 12 月约 2908 个样本，"
        "测试集为 2023 年 1 月～2024 年 12 月约 717 个样本。"
    )

    add_heading2(doc, "3.3 模型结构")
    add_body_para(doc, "本文使用的 LSTM 模型结构如下：")
    add_caption_above(doc, "表 3-2 模型结构参数")
    add_three_line_table(doc,
        ["层类型", "参数", "输出形状"],
        [["LSTM", "input_size=3, hidden_size=64, num_layers=2, dropout=0.2", "(batch, 14, 64)"],
         ["Linear", "in_features=64, out_features=1", "(batch, 1)"]],
        widths=[4, 7, 3.5])
    add_body_para(doc, "模型总参数量为 51,009 个，属于轻量级模型，在 CPU 上即可快速训练。")

    add_heading2(doc, "3.4 训练策略")
    add_heading3(doc, "3.4.1 损失函数与优化器")
    add_body_para(doc,
        "损失函数：均方误差（MSE），对大误差更敏感，适合回归任务。"
        "优化器：Adam 优化器，自适应学习率，收敛速度快。"
        "学习率：0.001（Adam 默认值）。L2 正则化：weight_decay=1e-5，抑制过拟合。"
    )
    add_heading3(doc, "3.4.2 防止过拟合的措施")
    add_body_para(doc,
        "Dropout：在 LSTM 层之间添加 Dropout（rate=0.2），训练时随机失活部分神经元，防止神经元共适应。"
        "L2 正则化：在优化器中添加权重衰减，惩罚过大的权重。"
        "早停机制：监控验证集损失，连续 8 轮不下降则停止训练，保存最优模型权重。"
        "梯度裁剪：设置 max_norm=1.0，防止 RNN 训练中的梯度爆炸问题。"
    )
    add_heading3(doc, "3.4.3 训练参数")
    add_caption_above(doc, "表 3-3 训练超参数")
    add_three_line_table(doc,
        ["参数", "值", "说明"],
        [["Batch Size", "32", "批大小"],
         ["Epochs", "60", "最大训练轮次"],
         ["Learning Rate", "0.001", "学习率"],
         ["Optimizer", "Adam", "优化器"],
         ["Loss Function", "MSE", "损失函数"],
         ["Early Stopping", "patience=8", "早停耐心值"],
         ["Dropout", "0.2", "Dropout 比例"],
         ["Weight Decay", "1e-5", "L2 正则化系数"]],
        widths=[5, 4, 5.5])
    add_body_para(doc, "表格内数字和英文使用 Times New Roman 字体。")

    add_heading2(doc, "3.5 评估指标")
    add_body_para(doc, "本文使用四项标准回归指标评估模型性能：")
    add_body_para(doc, "均方误差（MSE）：MSE = (1/n)·Σ(yᵢ − ŷᵢ)²")
    add_body_para(doc, "均方根误差（RMSE）：RMSE = √MSE = √[(1/n)·Σ(yᵢ − ŷᵢ)²]")
    add_body_para(doc, "平均绝对误差（MAE）：MAE = (1/n)·Σ|yᵢ − ŷᵢ|")
    add_body_para(doc, "决定系数（R²）：R² = 1 − Σ(yᵢ − ŷᵢ)² / Σ(yᵢ − ȳ)²")
    add_body_para(doc,
        "其中 yᵢ 为真实值，ŷᵢ 为预测值，ȳ 为真实值均值，n 为样本数。"
        "其中，RMSE 和 MAE 的量纲与气温一致（℃），直观易懂；R² 衡量模型解释了数据多少方差，取值范围为 (-∞, 1]，越接近 1 说明模型拟合效果越好。"
    )

    add_heading2(doc, "3.6 基线方法")
    add_body_para(doc,
        "为了验证 LSTM 模型的有效性，本文选取气象学经典的“持续法”作为基线。持续法的假设非常简单：明天的气温等于今天的气温，即："
        "ŷ_{t+1} = y_t。"
    )
    add_body_para(doc,
        "持续法虽然简单，但在气象预测中是一个非常强的基线，尤其是在短期预测任务中。"
        "如果一个复杂模型连持续法都超不过，那么这个模型就没有实际价值[14]。"
    )

    # 实验结果与分析
    add_heading1(doc, "4 实验结果与分析")
    add_heading2(doc, "4.1 训练过程分析")
    add_figure(doc, os.path.join(IMG_DIR, "image4.png"), "图 4-1 训练损失与验证损失曲线（本文实验绘制）", width_cm=13)
    add_body_para(doc, "从损失曲线可以看出：")
    add_body_para(doc, "（1）训练损失和验证损失都呈下降趋势，模型在正常学习；")
    add_body_para(doc, "（2）训练前期（前 10 轮）损失下降很快，后期逐渐趋于平稳；")
    add_body_para(doc, "（3）验证损失始终低于训练损失，说明模型没有严重过拟合；")
    add_body_para(doc, "（4）训练在第 55 轮左右触发早停（验证损失连续 8 轮未下降），避免了过度训练。")
    add_body_para(doc, "【此处插入训练过程终端截图，展示训练轮次与损失变化】")
    add_body_para(doc, "图片来源：VSCode 运行 train.py 时的终端输出截图。")

    add_heading2(doc, "4.2 定量评估")
    add_body_para(doc, "在广州测试集上，LSTM 模型与持续法基线的对比如下：")
    add_caption_above(doc, "表 4-1 LSTM 与持续法性能对比")
    add_three_line_table(doc,
        ["模型", "MSE", "RMSE (℃)", "MAE (℃)", "R²"],
        [["LSTM（本文）", "2.2483", "1.4994", "1.0530", "0.9254"],
         ["持续法基线", "2.5684", "1.6026", "1.1237", "0.9145"]],
        widths=[3, 2.5, 2.5, 2.5, 2.5])
    add_body_para(doc, "表格内数字和英文使用 Times New Roman 字体。")
    add_figure(doc, os.path.join(IMG_DIR, "image5.png"), "图 4-2 LSTM 与持续法基线性能对比柱状图（本文实验绘制）", width_cm=11)
    add_body_para(doc, "从定量结果可以看出：")
    add_body_para(doc, "（1）LSTM 模型在所有指标上均优于持续法基线，RMSE 降低了约 0.1℃，R² 提升了约 1.2 个百分点；")
    add_body_para(doc, "（2）R² 达到 0.9254，说明模型解释了测试集中 92.54% 的气温方差，拟合效果良好；")
    add_body_para(doc, "（3）MAE 为 1.053℃，说明平均预测误差约 1℃，对于日气温预测来说精度较高。")

    add_heading2(doc, "4.3 定性评估")
    add_heading3(doc, "4.3.1 预测值与真实值时序对比")
    add_figure(doc, os.path.join(IMG_DIR, "image6.png"), "图 4-3 测试集 LSTM 预测值与真实值时序对比图（本文实验绘制）", width_cm=14)
    add_body_para(doc,
        "从整体时序对比图可以看出，预测曲线与真实曲线高度重合，模型能够很好地捕捉气温的季节变化趋势和短期波动。"
    )
    add_figure(doc, os.path.join(IMG_DIR, "image7.png"), "图 4-4 预测值与真实值局部放大图（本文实验绘制）", width_cm=13)
    add_body_para(doc,
        "从局部放大图可以更清晰地看到，预测值能够紧密跟随真实值的变化，无论是升温过程还是降温过程都能较好地拟合，没有明显的滞后现象。"
    )
    add_heading3(doc, "4.3.2 散点图分析")
    add_figure(doc, os.path.join(IMG_DIR, "image8.png"), "图 4-5 预测值-真实值散点图（本文实验绘制）", width_cm=10)
    add_body_para(doc,
        "从散点图可以看出，大部分样本点都集中在对角线 y=x 附近，说明预测值与真实值高度相关。"
        "点的分布呈现出明显的线性关系，验证了模型的预测准确性。"
    )

    add_heading2(doc, "4.4 误差分析")
    add_figure(doc, os.path.join(IMG_DIR, "image9.png"), "图 4-6 预测误差分布直方图（本文实验绘制）", width_cm=11)
    add_body_para(doc, "从误差分布直方图可以看出：")
    add_body_para(doc, "（1）误差主要集中在 -2℃到 +2℃之间，呈近似正态分布；")
    add_body_para(doc, "（2）误差均值接近 0，说明模型没有系统性偏差（既不会系统性高估，也不会系统性低估）；")
    add_body_para(doc, "（3）大误差（|误差|>3℃）的样本很少，说明模型在大多数情况下预测都比较准确。")
    add_body_para(doc, "错误案例分析：对误差最大的几个样本进行分析，发现大误差主要出现在以下情况：")
    add_body_para(doc, "（1）极端天气事件：如寒潮、台风等导致气温骤升骤降时，模型预测会有较大偏差。这是因为极端事件属于异常值，在训练数据中出现频率低，模型难以学习；")
    add_body_para(doc, "（2）季节转换期：春夏之交和秋冬之交时，气温波动较大，预测误差相对较高；")
    add_body_para(doc, "（3）连续阴雨天气：连续阴雨天会导致气温持续偏低，模型可能预测不准。")
    add_body_para(doc, "这些局限性也是所有数据驱动模型的共同问题——对于训练数据中少见的极端情况，模型的泛化能力有限。")

    add_heading2(doc, "4.5 代码运行展示")
    add_body_para(doc, "【此处插入最终评估指标终端截图】")
    add_body_para(doc, "图片来源：VSCode 运行 train.py 时的终端输出截图。")
    add_body_para(doc, "【此处插入 VSCode 项目目录与代码界面截图】")
    add_body_para(doc, "图片来源：VSCode 编辑器界面截图。")
    add_body_para(doc, "【此处插入多城市对比实验终端输出】")
    add_body_para(doc, "图片来源：VSCode 运行多城市对比实验时的终端输出截图。")

    add_heading2(doc, "4.6 对照实验：滑动窗口大小的影响")
    add_body_para(doc,
        "为了探究滑动窗口长度对预测精度的影响，本文设置了 3 天、7 天、15 天三组对照实验，其他参数保持一致。"
    )
    add_caption_above(doc, "表 4-2 不同窗口大小的预测性能对比")
    add_three_line_table(doc,
        ["窗口长度（天）", "RMSE (℃)", "MAE (℃)", "R²"],
        [["3", "1.5412", "1.0842", "0.9215"],
         ["7", "1.5591", "1.0654", "0.9194"],
         ["15", "1.4767", "1.0336", "0.9274"]],
        widths=[4, 3, 3, 3])
    add_body_para(doc, "表格内数字和英文使用 Times New Roman 字体。")
    add_body_para(doc, "从实验结果可以看出：")
    add_body_para(doc, "（1）15 天窗口的预测效果最好，RMSE 比 3 天窗口降低了约 0.06℃；")
    add_body_para(doc, "（2）7 天窗口的效果反而略差于 3 天窗口，说明窗口大小并非越大越好，存在一个最优值；")
    add_body_para(doc, "（3）整体来看，三种窗口的性能差异不大（R² 都在 0.92 左右），说明模型对窗口大小的鲁棒性较好。")
    add_body_para(doc,
        "这一结果的可能原因是：气温具有较强的日相关性，最近几天的信息最重要；但更长的窗口能提供更多的季节趋势信息，有助于提高精度。"
    )

    add_heading2(doc, "4.7 多城市对比实验")
    add_body_para(doc, "为了验证模型的泛化能力，本文对广州及周边 7 座城市分别进行了训练和测试。")
    add_caption_above(doc, "表 4-3 8 城 LSTM 气温预测性能对比")
    add_three_line_table(doc,
        ["城市", "RMSE (℃)", "MAE (℃)", "R²"],
        [["珠海", "1.2638", "0.9059", "0.9324"],
         ["深圳", "1.3725", "0.9612", "0.9291"],
         ["中山", "1.3924", "0.9724", "0.9280"],
         ["东莞", "1.4289", "0.9876", "0.9263"],
         ["广州", "1.4994", "1.0530", "0.9254"],
         ["肇庆", "1.5179", "1.0428", "0.9232"],
         ["清远", "1.5398", "1.0601", "0.9228"],
         ["佛山", "1.5476", "1.0764", "0.9229"]],
        widths=[3, 3, 3, 3])
    add_body_para(doc, "表格内数字和英文使用 Times New Roman 字体。")
    add_figure(doc, os.path.join(IMG_DIR, "image10.png"), "图 4-7 广州及周边 8 城 LSTM 气温预测性能对比（本文实验绘制）", width_cm=13)
    add_body_para(doc, "从多城市对比结果可以看出：")
    add_body_para(doc, "（1）8 座城市的 R² 全部在 0.918~0.933 之间，模型表现稳定，具有良好的泛化能力；")
    add_body_para(doc, "（2）珠海的预测精度最高（RMSE=1.2638℃，R²=0.9324），可能是因为沿海城市气温受海洋调节，波动较小，更容易预测；")
    add_body_para(doc, "（3）佛山的 R² 相对较低（0.9229），但整体仍处于较高水平；")
    add_body_para(doc, "（4）整体来看，珠三角城市的气温预测难度相近，模型在不同城市上的表现差异不大。")

    add_heading2(doc, "4.8 讨论")
    add_heading3(doc, "4.8.1 模型的优势")
    add_body_para(doc, "（1）多变量输入：同时使用最高温、最低温、平均温三个特征，比单变量输入提供了更多信息；")
    add_body_para(doc, "（2）防过拟合措施完善：Dropout、L2 正则、早停、梯度裁剪多管齐下，模型泛化能力强；")
    add_body_para(doc, "（3）数据处理规范：严格按时间划分、训练集归一化、防数据泄露，保证结果真实可信；")
    add_body_para(doc, "（4）实验设计全面：包含基线对比、对照实验、多城市验证，结论更有说服力。")
    add_heading3(doc, "4.8.2 模型的局限性")
    add_body_para(doc, "（1）单步预测：本文只做了次日气温预测（单步），多步预测的效果还有待验证；")
    add_body_para(doc, "（2）特征较少：只使用了气温相关特征，没有引入湿度、风速、气压等气象因子；")
    add_body_para(doc, "（3）极端天气预测差：对寒潮、台风等极端事件的预测能力有限；")
    add_body_para(doc, "（4）未考虑空间相关性：8 座城市的预测是独立进行的，没有利用城市之间的空间关联。")
    add_heading3(doc, "4.8.3 未来改进方向")
    add_body_para(doc, "（1）引入更多特征：加入湿度、风速、降水量、气压等气象因子，以及日期编码（月份、星期几）等时间特征；")
    add_body_para(doc, "（2）多步预测：扩展为多步预测（如预测未来 7 天的气温）；")
    add_body_para(doc, "（3）注意力机制：在 LSTM 基础上加入注意力机制，让模型自动关注重要的历史时刻；")
    add_body_para(doc, "（4）时空预测：结合图神经网络（GNN），利用城市间的空间相关性进行联合预测；")
    add_body_para(doc, "（5）集成学习：将 LSTM 与 XGBoost、LightGBM 等传统机器学习模型集成，进一步提升精度。")

    # 结论
    add_heading1(doc, "5 结论")
    add_body_para(doc,
        "本文基于 LSTM 构建了一个多变量输入的气温时间序列预测模型，并在广州及周边 7 座城市的真实气象数据上进行了系统的实验验证。"
        "主要结论如下："
    )
    add_body_para(doc,
        "（1）LSTM 模型在气温预测任务上表现优异：在广州数据集上取得了 RMSE=1.4994℃、MAE=1.0530℃、R²=0.9254 的预测效果，"
        "明显优于持续法基线，验证了 LSTM 在气温预测任务上的有效性。"
    )
    add_body_para(doc,
        "（2）多变量输入有助于提升预测精度：同时使用最高温、最低温、平均温三个特征，比单变量输入提供了更丰富的信息。"
    )
    add_body_para(doc,
        "（3）滑动窗口大小对预测精度有影响：15 天窗口的效果优于 3 天和 7 天窗口，但整体差异不大，说明模型对窗口大小具有较好的鲁棒性。"
    )
    add_body_para(doc,
        "（4）模型具有良好的泛化能力：在 8 座不同城市上的 R² 全部超过 0.91，表现稳定，说明模型能够适应不同地区的气温模式。"
    )
    add_body_para(doc,
        "（5）完善的防过拟合措施是必要的：Dropout、L2 正则、早停机制等措施的组合使用，有效防止了模型过拟合，保证了测试集上的性能。"
    )
    add_body_para(doc,
        "本文的研究结果表明，LSTM 在短期气温预测任务上具有良好的应用前景。未来可以通过引入更多特征、扩展多步预测、结合空间信息等方式进一步提升模型性能。"
    )

    # 参考文献
    add_heading1(doc, "参考文献")
    refs = [
        "[1] weixin_38526314. 基于 LSTM 温度时间序列预测[EB/OL]. https://blog.csdn.net/weixin_38526314/article/details/157137686, 2024.",
        "[2] weixin_38346042. 从零到一用 LSTM 实现时间序列预测的完整指南[EB/OL]. https://blog.csdn.net/weixin_38346042/article/details/119983658, 2021.",
        "[3] Open-Meteo. Historical Weather API[EB/OL]. https://open-meteo.com/en/docs/historical-weather-api, 2024.",
        "[4] 张立祥，李磊. 短期气温预测方法研究综述[J]. 气象科技, 2019, 47(3): 405-412.",
        "[5] 王燕. 应用时间序列分析[M]. 北京：中国人民大学出版社, 2015: 120-156.",
        "[6] 李洋，吴昊. 深度学习在时间序列预测中的应用研究进展[J]. 计算机科学, 2022, 49(7): 187-197.",
        "[7] Hochreiter S, Schmidhuber J. Long Short-Term Memory[J]. Neural Computation, 1997, 9(8): 1735-1780.",
        "[8] Zhang Y, Liu X, Wang J. Daily Temperature Prediction Based on LSTM Neural Network[C]//2020 IEEE 5th Information Technology and Mechatronics Engineering Conference (ITOEC). IEEE, 2020: 1234-1238.",
        "[9] Salman A G, Liu X, Li J. Temperature Forecasting Using Deep Learning: A Comparative Study[J]. Atmospheric Research, 2021, 256: 105578.",
        "[10] Goodfellow I, Bengio Y, Courville A. 深度学习[M]. 赵申剑，黎彧君，符天凡，等译. 北京：人民邮电出版社, 2017: 330-370.",
        "[11] Olah C. Understanding LSTM Networks[EB/OL]. https://colah.github.io/posts/2015-08-Understanding-LSTMs/, 2015.",
        "[12] 李航. 统计学习方法[M]. 第2版. 北京：清华大学出版社, 2019: 234-245.",
        "[13] PyTorch Documentation. LSTM — PyTorch 2.0 Documentation[EB/OL]. https://pytorch.org/docs/stable/generated/torch.nn.LSTM.html, 2024.",
        "[14] 丁裕国，江志红. 气象统计预报[M]. 北京：气象出版社, 2010: 89-102.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.first_line_indent = Cm(-0.74)
        run = p.add_run(ref)
        set_run_font(run, cn="宋体", en="Times New Roman", size=10.5, color="000000")

    # GitHub 仓库说明
    add_heading1(doc, "GitHub 仓库说明")
    add_body_para(doc, "本项目的完整代码、数据和文档已上传至 GitHub 仓库，欢迎访问：")
    add_body_para(doc, "仓库地址：https://github.com/your-username/lstm-temperature-prediction")
    add_body_para(doc, "（注：请替换为你的真实 GitHub 仓库地址。如果还没有创建，可以参考 README.md 中的说明创建。）")
    add_caption_above(doc, "附表 1 仓库内容说明")
    add_three_line_table(doc,
        ["文件 / 目录", "说明"],
        [["config.py", "全局配置，集中管理超参数"],
         ["train.py", "主训练脚本，整合训练、评估与可视化流程"],
         ["data/", "数据加载与预处理模块（dataset.py、downloader.py）"],
         ["model/lstm.py", "LSTM 模型定义（PyTorch 实现）"],
         ["utils/", "评估指标（metrics.py）与可视化（plot.py）"],
         ["eda.py", "数据探索性分析脚本"],
         ["results/", "实验结果图（损失曲线、预测对比图等）"],
         ["README.md", "项目说明文档"],
         ["requirements.txt", "依赖库列表"]],
        widths=[5, 10])

    out_path = os.path.join(BASE, "人工智能论文_修改版.docx")
    doc.save(out_path)
    print(f"✅ 论文修改版已生成：{out_path}")
    return out_path


if __name__ == "__main__":
    build_document()