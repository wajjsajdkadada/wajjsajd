# -*- coding: utf-8 -*-
"""生成课程设计答辩 PPT（增强版：单词记忆 App）。"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

TEAL = RGBColor(0x2E, 0x7D, 0x6E)
TEAL_DARK = RGBColor(0x1F, 0x5F, 0x54)
BLUE = RGBColor(0x3B, 0x82, 0xF6)
ORANGE = RGBColor(0xE8, 0xA3, 0x3D)
RED = RGBColor(0xD9, 0x53, 0x4F)
GREEN = RGBColor(0x2E, 0x9E, 0x5B)
TEXT = RGBColor(0x1F, 0x29, 0x37)
TEXT2 = RGBColor(0x6B, 0x72, 0x80)
TEXT3 = RGBColor(0x9C, 0xA3, 0xAF)
LIGHT = RGBColor(0xF7, 0xF9, 0xF9)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xE5, 0xE7, 0xEB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Microsoft YaHei"
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def _set_font(run, size=14, bold=False, color=TEXT, font=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    # 中文字体要单独设置 eastasia，否则 PowerPoint 会用默认宋体
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = rPr.makeelement(qn('a:ea'), {})
        rPr.append(ea)
    ea.set('typeface', font)


def textbox(slide, x, y, w, h, lines, size=14, color=TEXT, bold=False,
            align=PP_ALIGN.LEFT, spacing=6, anchor=MSO_ANCHOR.TOP):
    """lines: list of (text, size, bold, color) tuples 或纯字符串列表"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        if isinstance(item, tuple):
            t, s, b, c = item
        else:
            t, s, b, c = item, size, bold, color
        r = p.add_run()
        r.text = t
        _set_font(r, s, b, c)
    return box


def rect(slide, x, y, w, h, fill, line=None, radius=None, shadow=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    if radius:
        shape.adjustments[0] = radius
    shape.shadow.inherit = False
    return shape


def card(slide, x, y, w, h):
    return rect(slide, x, y, w, h, CARD, line=LINE, radius=0.06)


def new_slide(title=None, subtitle=None, number=None):
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = LIGHT
    if title:
        rect(slide, 0, 0, 0.16, 1.05, TEAL)
        textbox(slide, 0.5, 0.28, 10.5, 0.6, [(title, 26, True, TEXT)])
        if subtitle:
            textbox(slide, 0.5, 0.86, 11.5, 0.35, [(subtitle, 12, False, TEXT2)])
        if number:
            textbox(slide, 11.6, 0.32, 1.2, 0.4, [(number, 12, False, TEXT3)], align=PP_ALIGN.RIGHT)
    return slide


def picture(slide, path, x, y, h, w=None):
    """按高度放图片（竖屏手机截图等比）。"""
    from PIL import Image
    im = Image.open(path)
    ratio = im.width / im.height
    ww = h * ratio if w is None else w
    slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(ww), Inches(h))
    return ww


def table(slide, x, y, w, h, rows, col_widths=None, header_fill=TEAL,
          size=11, header_size=11):
    tbl_shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                       Inches(w), Inches(h))
    tbl = tbl_shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Emu(int(Inches(w) * cw / total))
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = str(val)
            if r == 0:
                _set_font(run, header_size, True, WHITE)
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_fill
            else:
                _set_font(run, size, c == 0, TEXT)
                cell.fill.solid()
                cell.fill.fore_color.rgb = CARD if r % 2 else LIGHT
    return tbl_shape


IMG = r"D:\dancijiyi\素材"
OUT = r"D:\dancijiyi\交付\单词记忆App-项目介绍.pptx"

# ============ 1 封面 ============
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = TEAL
rect(s, 8.9, -1.2, 6.5, 6.5, TEAL_DARK, radius=0.15)
rect(s, 10.5, 3.4, 4.2, 4.2, RGBColor(0x28, 0x6E, 0x61), radius=0.1)
textbox(s, 1.0, 2.0, 11, 1.0, [("单词记忆 App", 48, True, WHITE)])
textbox(s, 1.0, 3.1, 11, 0.6, [("基于艾宾浩斯-Δ 算法的离线单词记忆应用", 22, False, RGBColor(0xDD, 0xEE, 0xEA))])
textbox(s, 1.0, 3.95, 11, 0.5, [("B4 主 App  +  P1 桌面小组件伴生模块", 16, False, RGBColor(0xBF, 0xE0, 0xD9))])
rect(s, 1.0, 4.7, 1.2, 0.05, ORANGE)
textbox(s, 1.0, 5.2, 9, 0.5, [("姓名：__________    学号：__________    指导教师：__________", 14, False, RGBColor(0xDD, 0xEE, 0xEA))])
textbox(s, 1.0, 5.75, 9, 0.5, [("Android 课程设计 · 2026.12", 14, False, RGBColor(0xBF, 0xE0, 0xD9))])

# ============ 2 选题与定位 ============
s = new_slide("选题定位：解决什么问题", "痛点 → 方案", "01")
items = [
    ("痛点 1", "不知道今天该背哪些词\n排序靠感觉，容易拖", "算法生成今日队列", TEAL),
    ("痛点 2", "想不起打开 App\n全靠自律", "桌面小组件：一眼可见、一键过词", BLUE),
    ("痛点 3", "网络差 / 没流量\n依赖云同步", "纯离线，导入本地文件即可", ORANGE),
]
for i, (tag, pain, sol, color) in enumerate(items):
    x = 0.7 + i * 4.25
    card(s, x, 1.6, 3.9, 4.6)
    rect(s, x, 1.6, 3.9, 0.12, color, radius=0.4)
    textbox(s, x + 0.3, 1.95, 3.3, 0.4, [(tag, 12, True, color)])
    textbox(s, x + 0.3, 2.4, 3.3, 1.5, [(pain, 15, False, TEXT)], spacing=4)
    rect(s, x + 0.3, 4.05, 0.6, 0.04, LINE)
    textbox(s, x + 0.3, 4.25, 3.3, 0.4, [("我的方案", 11, True, TEXT2)])
    textbox(s, x + 0.3, 4.65, 3.3, 1.2, [(sol, 15, True, color)], spacing=4)
textbox(s, 0.7, 6.55, 12, 0.5, [("一句话：把「今天背哪些词」交给算法，把「提醒」交给桌面小组件。", 15, True, TEAL)])

# ============ 3 功能全景 ============
s = new_slide("功能全景", "6 个页面 + 练习模式 + 小组件伴生模块", "02")
feats = [
    ("必做 ①", "词库导入", "CSV 文件（SAF 免存储权限）、失败精确到行号、去重 / 合并更新"),
    ("必做 ②", "复习队列", "今日队列优先级排序、翻牌三档反馈、结算统计、再复习一轮"),
    ("必做 ③", "桌面小组件", "P1 伴生模块：今日待复习数、快捷「已复习」、四条刷新链路"),
    ("自选", "艾宾浩斯-Δ 算法", "阶段表 5min→60d、难度系数、抖动、掌握判定，参数可配置"),
    ("增强", "练习模式", "看词选义（4 选 1）/ 听音拼写 / 例句填空，纯自测不改排期"),
    ("增强", "学习统计", "今日 / 本周 / 累计复习数、正确率、掌握进度"),
    ("增强", "联网功能", "在线查词 + 每日一词：联网取音标 / 释义 / 例句，一键入库"),
    ("增强", "生词本 / 词库管理", "收藏筛选；新建 / 切换 / 重命名 / 归档 / 彻底删除"),
]
for i, (tag, name, desc) in enumerate(feats):
    col, row = i % 2, i // 2
    x = 0.6 + col * 6.2
    y = 1.35 + row * 1.35
    card(s, x, y, 6.0, 1.18)
    rect(s, x + 0.18, y + 0.22, 0.72, 0.32, TEAL if tag.startswith("必做") else (BLUE if tag == "增强" else ORANGE), radius=0.4)
    textbox(s, x + 0.18, y + 0.255, 0.72, 0.28, [(tag, 10, True, WHITE)], align=PP_ALIGN.CENTER)
    textbox(s, x + 1.05, y + 0.16, 4.7, 0.35, [(name, 15, True, TEXT)])
    textbox(s, x + 1.05, y + 0.56, 4.7, 0.5, [(desc, 11, False, TEXT2)], spacing=2)

# ============ 4 系统架构 ============
s = new_slide("系统架构：四模块单向依赖", "MVVM + 协程 + Flow", "03")
# 模块图
boxes = [
    (0.7, 2.0, 2.6, 1.0, ":app", "主 App\n6 页面 + ViewModel", TEAL),
    (4.0, 2.0, 2.6, 1.0, ":widget", "P1 桌面小组件\nAppWidget", BLUE),
    (7.3, 2.0, 2.6, 1.0, ":core-data", "Room / DAO\nRepository / 导入解析", ORANGE),
    (10.6, 2.0, 2.2, 1.0, ":core-domain", "艾宾浩斯算法\n零 Android 依赖", GREEN),
]
for x, y, w, h, name, desc, color in boxes:
    card(s, x, y, w, h)
    rect(s, x, y, 0.1, h, color)
    textbox(s, x + 0.22, y + 0.14, w - 0.3, 0.3, [(name, 15, True, color)])
    textbox(s, x + 0.22, y + 0.5, w - 0.3, 0.45, [(desc.replace("\n", " · "), 10, False, TEXT2)])
for i in range(3):
    x1 = boxes[i][0] + boxes[i][2]
    # 箭头用简单三角形
    sh = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x1 + 0.04), Inches(2.32), Inches(0.5), Inches(0.36))
    sh.fill.solid(); sh.fill.fore_color.rgb = TEXT3
    sh.line.fill.background(); sh.shadow.inherit = False
# 说明
card(s, 0.7, 3.6, 5.9, 3.0)
textbox(s, 1.0, 3.8, 5.3, 0.4, [("设计要点", 15, True, TEAL)])
textbox(s, 1.0, 4.25, 5.3, 2.3, [
    ("• UI 只依赖领域接口（WordRepository / ReviewQueueRepository）", 12, False, TEXT),
    ("• app 不接触 Room 类型（走 DataFactory），换持久化实现不动 UI", 12, False, TEXT),
    ("• 算法层零 Android 依赖 → 纯 JVM 单测，不需要模拟器", 12, False, TEXT),
    ("• widget 不引用 app 类，点击跳转用显式类名字符串", 12, False, TEXT),
], spacing=8)
card(s, 6.9, 3.6, 5.9, 3.0)
textbox(s, 7.2, 3.8, 5.3, 0.4, [("数据流", 15, True, BLUE)])
textbox(s, 7.2, 4.25, 5.3, 2.3, [
    ("• 用户操作 → ViewModel → Repository（suspend）→ Room 写入", 12, False, TEXT),
    ("• Room Flow 发射变化 → UiState 重组 → 界面刷新", 12, False, TEXT),
    ("• 界面不持有可变状态，也不手动刷新列表", 12, False, TEXT),
    ("• 小组件与主 App 共享同一个 Room 单例（同进程）", 12, False, TEXT),
], spacing=8)

# ============ 5 数据存储（Q1）============
s = new_slide("数据是如何存储的？", "代码问答卷 Q1", "04")
card(s, 0.6, 1.3, 7.3, 5.8)
textbox(s, 0.9, 1.45, 6.8, 0.45, [("本地 Room（SQLite），8 张表，数据库版本 v3", 15, True, TEAL)])
rows = [
    ["表", "作用", "关键点"],
    ["wordbook", "词库", "archived_at 归档（不删数据，统计保留）"],
    ["word", "单词", "(book_id, spelling_lower) 联合唯一，去重/搜索"],
    ["review_state", "记忆状态（1:1）", "stage / ease / next_due_at / is_mastered"],
    ["review_log", "复习流水（只增）", "存间隔 interval_ms，可复现算法决策"],
    ["import_record", "导入记录", "成功/取消/失败都记"],
    ["setting", "键值配置", "algo.* 存算法参数"],
    ["review_session", "复习会话（v2）", "date_key 一天一会话（唯一）"],
    ["queue_item", "队列项（v2）", "(session_id, word_id) 唯一，状态 PENDING/ANSWERED/SKIPPED"],
]
table(s, 0.9, 2.0, 6.7, 4.4, rows, col_widths=[1.5, 1.7, 3.5], size=9.5, header_size=10)
card(s, 8.2, 1.3, 4.6, 5.8)
textbox(s, 8.5, 1.45, 4.0, 0.4, [("迁移与读取", 15, True, BLUE)])
textbox(s, 8.5, 1.95, 4.0, 4.9, [
    ("• v1 → v2：新增 review_session / queue_item 两张表", 12, False, TEXT),
    ("• v2 → v3：word 新增 is_favorite 列（DEFAULT 0）", 12, False, TEXT),
    ("• 手写 Migration，**关闭 fallbackToDestructiveMigration** → 不清用户数据", 12, False, TEXT),
    ("• exportSchema=true，schema JSON 入库供 Room 启动校验", 12, False, TEXT),
    ("• 全部查询用 Flow，写库后界面自动刷新", 12, False, TEXT),
    ("• 事务：作答 = 改状态 + 写流水 + 出队 + 计数，同一事务", 12, False, TEXT),
    ("• 纯离线、不上云；导入走 SAF 读本地文件", 12, True, TEAL),
], spacing=10)
textbox(s, 8.5, 6.25, 4.0, 0.6, [("结论：数据在本地 SQLite，不依赖任何服务器或账号", 11, True, BLUE)])

# ============ 6 UI 设计（Q2）============
s = new_slide("UI 是如何设计的？", "代码问答卷 Q2", "05")
card(s, 0.6, 1.3, 6.1, 5.8)
textbox(s, 0.9, 1.45, 5.6, 0.4, [("技术方案", 15, True, TEAL)])
textbox(s, 0.9, 1.95, 5.6, 4.9, [
    ("• 原生 View 体系：Activity + XML + RecyclerView（未用 Compose）", 12, False, TEXT),
    ("• MVVM + 单向数据流：ViewModel 暴露 StateFlow<UiState>", 12, False, TEXT),
    ("• sealed interface 穷尽 Loading / 空态 / 错误 / 内容 四态", 12, False, TEXT),
    ("• 统一主题：colors / dimens / styles 三件套", 12, False, TEXT),
    ("   主色青绿 #2E7D6E，圆角 8/12/20dp，水波纹按压", 11, False, TEXT2),
    ("• 首页：渐变头部 + 3 张数据卡 + 渐变主 CTA + 功能宫格", 12, False, TEXT),
    ("• 列表：卡片化 + ListAdapter/DiffUtil（增量刷新）", 12, False, TEXT),
    ("• BaseActivity 统一处理 Android 15 强制 edge-to-edge 的状态栏内边距", 12, False, TEXT),
], spacing=9)
# 右侧配图：首页 + 列表
picture(s, f"{IMG}\\首页-词库3750词.png", 7.2, 1.55, 4.9)
picture(s, f"{IMG}\\生词本-收藏筛选.png", 9.55, 1.55, 4.9)
textbox(s, 7.2, 6.55, 5.6, 0.4, [("首页（左）与单词列表（右）", 10, False, TEXT3)], align=PP_ALIGN.CENTER)

# ============ 7 核心算法 ============
s = new_slide("核心算法：艾宾浩斯-Δ", "阶段表 + 难度系数 + 抖动 + 掌握判定", "06")
card(s, 0.6, 1.3, 6.2, 2.5)
textbox(s, 0.9, 1.42, 5.6, 0.4, [("阶段表（10 档）", 14, True, TEAL)])
stages = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]
ints = ["5m", "30m", "12h", "1d", "2d", "4d", "7d", "15d", "30d", "60d"]
for i, (st, iv) in enumerate(zip(stages, ints)):
    x = 0.95 + i * 0.58
    rect(s, x, 1.95, 0.5, 0.72, TEAL if i < 8 else GREEN, radius=0.12)
    textbox(s, x, 1.98, 0.5, 0.28, [(st, 10, True, WHITE)], align=PP_ALIGN.CENTER)
    textbox(s, x - 0.06, 2.32, 0.62, 0.28, [(iv, 9, False, WHITE)], align=PP_ALIGN.CENTER)
textbox(s, 0.9, 2.85, 5.6, 0.8, [
    ("stage ≥ 8 且遗忘 ≤ 2 次 → 判定为「已掌握」", 12, True, GREEN),
    ("间隔夹取 5min ~ 180d", 11, False, TEXT2),
])
rows = [
    ["反馈", "阶段", "难度系数", "间隔"],
    ["不认识", "−2", "−0.20", "新阶段基础值"],
    ["模糊", "不变", "−0.05", "减半（≥10min）"],
    ["认识", "+1", "+0.05", "基础 × ease/2.5"],
    ["熟练", "+2（≤9）", "+0.10", "同上"],
]
table(s, 0.9, 3.85, 5.7, 2.3, rows, col_widths=[1.1, 1.0, 1.1, 2.1], size=10, header_size=11)
card(s, 7.0, 1.3, 5.8, 5.8)
textbox(s, 7.3, 1.45, 5.2, 0.4, [("三个自制约束（不是照抄 SM-2）", 14, True, BLUE)])
textbox(s, 7.3, 2.0, 5.2, 4.9, [
    ("① mod = ease/2.5 只在 stage ≥ 2 生效", 13, True, TEXT),
    ("   分钟级上乘 1.1 没意义，只会算出「5 分钟变 5.6 分钟」", 11, False, TEXT2),
    ("② 抖动 ±5% 只在 stage ≥ 4", 13, True, TEXT),
    ("   目的是打散「批量导入→同时到期」的尖峰", 11, False, TEXT2),
    ("③ 掌握看「阶段 + 遗忘次数」两个条件", 13, True, TEXT),
    ("   反复忘的词不算掌握，避免误判退出队列", 11, False, TEXT2),
    ("参数全部可配置（每日上限 / 抖动开关），改完立即生效", 12, True, TEAL),
    ("调度器纯 Kotlin，零 Android 依赖 → 11 个单测覆盖", 12, False, TEXT),
], spacing=9)

# ============ 8 复习与练习 ============
s = new_slide("复习交互与练习模式", "三档反馈 · 翻牌 · 三种练习题型", "07")
# 左侧复习页文字
card(s, 0.6, 1.3, 5.4, 5.8)
textbox(s, 0.9, 1.45, 4.9, 0.4, [("复习页（走调度）", 15, True, TEAL)])
textbox(s, 0.9, 1.95, 4.9, 4.9, [
    ("• 卡片：正面单词 / 背面释义，点击或左右滑动翻面（rotationY 动画）", 12, False, TEXT),
    ("• 未翻牌时三档反馈按钮禁用，防止瞎点", 12, False, TEXT),
    ("• 不认识（红）/ 模糊（橙）/ 认识（绿）→ 写状态 + 写流水 + 出队", 12, False, TEXT),
    ("• 结算页：词数、答对率、平均耗时、跳过数、三档分布条", 12, False, TEXT),
    ("• 「再复习一轮」：重置今天会话队列项，可重复练", 12, False, TEXT),
    ("练习模式（纯自测，不改记忆排期）", 13, True, BLUE),
    ("• 看词选义（4 选 1）/ 听音拼写 / 例句填空", 12, False, TEXT),
    ("• 例句填空：挖空目标词 + 中文翻译 + 释义提示", 12, False, TEXT),
], spacing=8)
picture(s, f"{IMG}\\再复习一轮-结算页.png", 6.4, 1.55, 4.9)
picture(s, f"{IMG}\\练习-例句填空.png", 8.75, 1.55, 4.9)
picture(s, f"{IMG}\\练习-听音拼写.png", 11.1, 1.55, 4.2)
textbox(s, 6.4, 6.55, 6.0, 0.4, [("结算页 · 例句填空 · 听音拼写", 10, False, TEXT3)], align=PP_ALIGN.CENTER)

# ============ 9 小组件（P1）============
s = new_slide("P1 桌面小组件（伴生模块）", "2×2 · 四态 · 四条刷新链路", "08")
card(s, 0.6, 1.3, 5.9, 2.6)
textbox(s, 0.9, 1.42, 5.3, 0.4, [("功能", 14, True, TEAL)])
textbox(s, 0.9, 1.9, 5.3, 1.9, [
    ("• 2×2（110dp）、可拉伸；显示今日待复习数 + 「下一个：某某词」", 12, False, TEXT),
    ("• 四态：有任务 / 今日已完成 / 还没有词库 / 读取失败", 12, False, TEXT),
    ("• 点击整卡 → 复习页；「已复习」按钮 → 快捷过掉队首词", 12, False, TEXT),
    ("• 快捷操作复用队列引擎（写流水 + 会话计数），与 App 点「认识」等价", 12, False, TEXT),
], spacing=8)
card(s, 6.8, 1.3, 6.0, 2.6)
textbox(s, 7.1, 1.42, 5.4, 0.4, [("四条刷新链路", 14, True, BLUE)])
textbox(s, 7.1, 1.9, 5.4, 1.9, [
    ("① 系统 onUpdate：添加组件 / 开机 / 时区变化 / 每 30 分钟兜底", 12, False, TEXT),
    ("② App 启动写完种子数据后主动刷新一次", 12, False, TEXT),
    ("③ **主 App 写库后 WidgetSync.notifyDataChanged() 实时刷新（≤1s）**", 12, True, BLUE),
    ("④ WorkManager 每日 00:05 跨天归零", 12, False, TEXT),
], spacing=8)
card(s, 0.6, 4.15, 6.2, 2.9)
textbox(s, 0.9, 4.3, 5.6, 0.4, [("数据一致性", 14, True, ORANGE)])
textbox(s, 0.9, 4.8, 5.6, 2.1, [
    ("• 组件与主 App 同进程、同一个 Room 单例、同一份 db 文件", 12, False, TEXT),
    ("• 不需要 ContentProvider / AIDL", 12, False, TEXT),
    ("• 首页提供「小组件数据自检」：observeDueCount 与各词库求和对比", 12, False, TEXT),
    ("• widget 不引用 app 类，跳转用显式类名字符串", 12, False, TEXT),
], spacing=8)
card(s, 7.1, 4.15, 5.7, 2.9)
textbox(s, 7.4, 4.3, 5.1, 0.4, [("线程与兜底", 14, True, GREEN)])
textbox(s, 7.4, 4.8, 5.1, 2.1, [
    ("• onUpdate 主线程 10 秒预算 → goAsync() + IO 协程", 12, False, TEXT),
    ("• finally 必调 pending.finish()，否则广播泄漏", 12, False, TEXT),
    ("• 读库异常 → 渲染「读取失败」兜底视图，绝不影响主 App", 12, False, TEXT),
    ("• 跨天归零用 PeriodicWorkRequest + UPDATE 防堆积", 12, False, TEXT),
], spacing=8)

# ============ 10 联网与权限（Q3）============
s = new_slide("哪部分需要联网？权限如何降级？", "代码问答卷 Q3", "09")
card(s, 0.6, 1.3, 6.2, 2.7)
textbox(s, 0.9, 1.42, 5.6, 0.4, [("联网功能：在线查词 + 每日一词", 15, True, BLUE)])
textbox(s, 0.9, 1.9, 5.6, 2.4, [
    ("• 在线查词：列表右上角「查词」→ 输入英文单词 → 回车", 11, False, TEXT),
    ("• 每日一词：首页卡片按日期取词 → 联网取音标/释义/例句 → 点击加入词库", 11, False, TEXT),
    ("• 获取：音标 + 释义 + 例句（dictionaryapi.dev，免费、无需 API Key）", 11, False, TEXT),
    ("• 结果可一键「加入词库」；断网时明确提示，其余功能完全离线", 11, False, TEXT),
    ("• 实现不引网络库：HttpURLConnection + org.json", 11, False, TEXT),
], spacing=6)
card(s, 7.0, 1.3, 5.8, 2.7)
textbox(s, 7.3, 1.42, 5.2, 0.4, [("其余全部离线", 15, True, TEAL)])
textbox(s, 7.3, 1.9, 5.2, 2.0, [
    ("• 词库导入（SAF 本地文件）、复习队列与算法", 12, False, TEXT),
    ("• 单词列表 / 详情、学习统计、练习模式", 12, False, TEXT),
    ("• 每日提醒（WorkManager 本地调度）、桌面小组件", 12, False, TEXT),
    ("• 单词朗读：系统 TTS 本地合成（无语音包会提示安装）", 12, False, TEXT),
], spacing=8)
rows = [
    ["权限", "用途", "拒绝后怎么办"],
    ["存储权限", "**主路径不申请**：SAF 系统文件选择器", "无需降级；API≤32 另有下载目录直读通道，被拒可用手动添加"],
    ["通知权限", "每日 21:00 复习提醒（Android 13+）", "提示「把桌面小组件放到桌面，效果一样」+ 去系统设置"],
    ["网络权限", "在线查词 / 每日一词", "提示网络不可用，其余功能照常"],
]
table(s, 0.6, 4.2, 12.0, 2.3, rows, col_widths=[1.4, 3.4, 6.0], size=10, header_size=11)
textbox(s, 0.6, 6.65, 12, 0.5, [("思路：能少要一个权限就少要一个——SAF 让「存储权限被拒」这条降级路径直接消失。", 12, True, TEAL)])

# ============ 11 工程质量与测试 ============
s = new_slide("工程质量与测试", "自测 + 修复清单", "10")
card(s, 0.6, 1.3, 5.9, 5.8)
textbox(s, 0.9, 1.45, 5.3, 0.4, [("质量保障", 15, True, TEAL)])
textbox(s, 0.9, 1.95, 5.3, 5.0, [
    ("• 单元测试：算法 11 + CSV 解析 9 + 提醒定时 4 = 24 个，全绿", 12, False, TEXT),
    ("• Room KSP 在编译期校验全部 @Query（真的拦下过 SQL 错误）", 12, False, TEXT),
    ("• 全流程静态走查 + 模拟器端到端实测", 12, False, TEXT),
    ("• 崩溃兜底：DefaultUncaughtExceptionHandler 写 crash.log，下次启动提示", 12, False, TEXT),
    ("• 权限降级 / 全状态 UI（无白屏）/ 错误提示统一", 12, False, TEXT),
    ("• 数据库 v1→v2→v3 手写迁移，不清用户数据", 12, False, TEXT),
    ("• 导出 Room schema 入库校验", 12, False, TEXT),
], spacing=9)
card(s, 6.9, 1.3, 5.9, 5.8)
textbox(s, 7.2, 1.45, 5.3, 0.4, [("联调中发现并修复的问题（节选）", 15, True, RED)])
textbox(s, 7.2, 1.95, 5.3, 5.0, [
    ("• 当天复习完再来新词 → date_key 唯一索引冲突崩溃", 11.5, False, TEXT),
    ("   修复：重开会话追加队列项，而不是新建会话", 10.5, False, TEXT2),
    ("• 一轮复习完无法再练 → 新增「再复习一轮」重置当天会话", 11.5, False, TEXT),
    ("• API 37 强制沉浸式把列表标题/按钮压到状态栏下", 11.5, False, TEXT),
    ("   修复：BaseActivity 统一加状态栏内边距", 10.5, False, TEXT2),
    ("• 导入合并语义：新文件空值会清空已有音标/例句 → 改为非空才覆盖", 11.5, False, TEXT),
    ("• 朗读音量小：媒体音量低时自动抬到 80%，声明音频属性为语音/媒体", 11.5, False, TEXT),
    ("• 快捷已复习的 0ms 拉低平均耗时 → 统计加 duration_ms>0", 11.5, False, TEXT),
], spacing=6)

# ============ 12 交付：基础版 vs 增强版 ============
s = new_slide("交付说明：两个课程包", "同一套代码，按课程要求拆分", "11")
rows = [
    ["功能", "基础版（学分低）", "增强版（学分高）"],
    ["首页 / 列表 / 详情 / 复习 / 算法参数", "✅", "✅"],
    ["朗读（单词 + 例句）、收藏、每日提醒", "✅", "✅"],
    ["桌面小组件（P1 伴生模块）", "❌", "✅"],
    ["在线查词 / 每日一词（联网）", "❌", "✅"],
    ["练习模式（选义 / 拼写 / 例句填空）", "❌", "✅"],
    ["学习统计页", "❌", "✅"],
    ["词库管理（切换 / 归档 / 删除）", "❌", "✅"],
    ["包名 / 应用名", "com.dancijiyi.basic\n单词记忆（基础版）", "com.dancijiyi.app\n单词记忆"],
]
table(s, 0.9, 1.35, 11.5, 4.6, rows, col_widths=[5.2, 3.1, 3.2], size=11, header_size=12)
textbox(s, 0.9, 6.15, 11.5, 0.9, [
    ("两个 Zip 内容一致：源代码（已移除 build / .gradle / .idea 等中间产物）、项目报告、演示视频（共用一段）、简要 PPT、代码问答卷", 11, False, TEXT2),
    ("演示视频只录增强版即可；代码问答卷三问答案已在第 04 / 05 / 09 页给出。", 11, False, TEXT2),
])

# ============ 13 总结 ============
s = new_slide("总结与展望", "", "12")
card(s, 0.6, 1.3, 6.2, 2.6)
textbox(s, 0.9, 1.5, 5.6, 0.4, [("交付成果", 15, True, TEAL)])
textbox(s, 0.9, 2.0, 5.6, 1.8, [
    ("• 三项必做全部完成 + 艾宾浩斯-Δ 自选算法", 13, False, TEXT),
    ("• 增强版 10 个页面 + P1 桌面小组件", 13, False, TEXT),
    ("• 4 模块 / 8 表 / v3 迁移 / 24 个单元测试", 13, False, TEXT),
    ("• 纯离线可用的完整背单词闭环", 13, False, TEXT),
], spacing=8)
card(s, 7.0, 1.3, 5.8, 2.6)
textbox(s, 7.3, 1.5, 5.2, 0.4, [("已知不足", 15, True, RED)])
textbox(s, 7.3, 2.0, 5.2, 1.8, [
    ("• 例句数据只有部分词有（需导入带 example 的 CSV）", 12, False, TEXT),
    ("• 在线查词只有英文释义（无中文翻译）", 12, False, TEXT),
    ("• 提醒时间固定 21:00、无深色模式", 12, False, TEXT),
    ("• 仅单元测试，无 UI 自动化测试", 12, False, TEXT),
], spacing=8)
card(s, 0.6, 4.15, 6.2, 2.6)
textbox(s, 0.9, 4.35, 5.6, 0.4, [("后续可做", 15, True, BLUE)])
textbox(s, 0.9, 4.85, 5.6, 1.7, [
    ("• 例句数据补全 / 中文释义接入", 12, False, TEXT),
    ("• 每日新词配额（新学 + 复习分开）", 12, False, TEXT),
    ("• 打卡日历 / 连续天数", 12, False, TEXT),
    ("• 云同步（需账号体系）", 12, False, TEXT),
], spacing=8)
card(s, 7.0, 4.15, 5.8, 2.6, )
textbox(s, 7.3, 4.35, 5.2, 0.4, [("答疑提示", 15, True, ORANGE)])
textbox(s, 7.3, 4.85, 5.2, 1.7, [
    ("• 为什么不用 Compose：课程要求 RecyclerView，已留档变更说明", 12, False, TEXT),
    ("• 为什么不用 Hilt：手写 AppContainer 足够，少一层 KSP", 12, False, TEXT),
    ("• 为什么不用 opencsv：需要精确到行号的错误定位", 12, False, TEXT),
    ("• 数组组件怎么同步数据：同进程共享 Room 单例 + 写库后主动刷新", 12, False, TEXT),
], spacing=7)
textbox(s, 0.6, 6.95, 12, 0.4, [("谢谢观看", 16, True, TEAL)], align=PP_ALIGN.CENTER)

import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
