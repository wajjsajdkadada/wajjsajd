# -*- coding: utf-8 -*-
"""生成《代码问答卷》docx（三问统一简要回答）。"""
import os
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = r"D:\dancijiyi\交付\代码问答卷.docx"
TEAL = RGBColor(0x1F, 0x5F, 0x54)
GREY = RGBColor(0x6B, 0x72, 0x80)
doc = Document()

# 页面：A4，左右 3.2cm 与模板风格一致
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = sec.right_margin = Cm(3.2)
sec.top_margin = sec.bottom_margin = Cm(2.5)


def font(run, name='宋体', size=10.5, bold=False, color=None, ascii_name=None):
    run.font.name = ascii_name or name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('w:eastAsia'))
    if ea is None:
        ea = OxmlElement('w:eastAsia')
        rPr.append(ea)
    ea.set(qn('w:val'), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def p(text='', size=10.5, bold=False, align=None, color=None, space_after=4,
      font_name='宋体', indent_cm=0.0, ascii_name=None):
    par = doc.add_paragraph()
    if align is not None:
        par.alignment = align
    par.paragraph_format.space_after = Pt(space_after)
    par.paragraph_format.line_spacing = 1.3
    if indent_cm:
        par.paragraph_format.left_indent = Cm(indent_cm)
    if text:
        r = par.add_run(text)
        font(r, font_name, size, bold, color, ascii_name)
    return par


def q(num, text):
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(12)
    par.paragraph_format.space_after = Pt(4)
    r = par.add_run(f"{num}. {text}")
    font(r, '黑体', 14, True, TEAL, ascii_name='Arial')


def bullet(text, size=10.5):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(3)
    par.paragraph_format.left_indent = Cm(0.55)
    par.paragraph_format.first_line_indent = Cm(-0.35)
    par.paragraph_format.line_spacing = 1.3
    r = par.add_run('• ' + text)
    font(r, '宋体', size)


# 标题
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_after = Pt(4)
r = t.add_run('代码问答卷')
font(r, '黑体', 22, True, TEAL, ascii_name='Arial')
st = doc.add_paragraph()
st.alignment = WD_ALIGN_PARAGRAPH.CENTER
st.paragraph_format.space_after = Pt(14)
r = st.add_run('项目：单词记忆 App（基于艾宾浩斯-Δ 算法的离线单词记忆应用）')
font(r, '宋体', 11, False, GREY)

info = doc.add_table(rows=2, cols=2)
info.style = 'Table Grid'
info.alignment = 1
for ci, label in enumerate(['姓名（请填写）', '学号（请填写）']):
    cell = info.cell(0, ci)
    cell.text = ''
    r = cell.paragraphs[0].add_run(label)
    font(r, '宋体', 10.5)
for ci, val in enumerate(['课程名称：Android 移动应用开发（增强版）', '日期：2026 年 12 月 20 日']):
    cell = info.cell(1, ci)
    cell.text = ''
    r = cell.paragraphs[0].add_run(val)
    font(r, '宋体', 10.5)
doc.add_paragraph().paragraph_format.space_after = Pt(2)

# ================= 第 1 问 =================
q(1, "数据是如何存储的？")
p("本 App 采用本地 Room（SQLite）存储，本地数据不上云、不依赖账号；联网功能（在线查词 / 每日一词）"
  "拿到结果后会写入本地词库。共 8 张表：", indent_cm=0.0)
bullet("wordbook 词库；word 单词；review_state 记忆状态（与 word 1:1）；review_log 复习流水（只增）；")
bullet("import_record 导入记录；setting 键值配置；review_session 复习会话；queue_item 队列项。")
p("关键设计：")
bullet("去重：word 上 (book_id, spelling_lower) 联合唯一索引；搜索用 spelling_lower 前缀匹配。")
bullet("复习流水存 interval_ms，可复现算法决策；作答在同一个事务里「更新状态 + 写流水 + 出队 + 会话计数」。")
bullet("数据库版本 v3，手写迁移：v1→v2 新增 review_session / queue_item；v2→v3 给 word 增加 "
       "is_favorite 收藏列（DEFAULT 0）。关闭破坏性降级，升级不清用户数据；exportSchema=true 导出 schema 供 Room 启动校验。")
bullet("界面用 Flow 做响应式查询：写库后列表/详情/统计/小组件自动刷新，不需要手动刷新。")

# ================= 第 2 问 =================
q(2, "UI 是如何设计的？")
p("采用原生 View 体系（Activity + XML 布局 + RecyclerView，未使用 Compose），架构为 MVVM + 单向数据流：")
bullet("ViewModel 暴露 StateFlow<UiState>，用 sealed interface 穷尽 Loading / 空态 / 错误 / 内容 四态，"
       "界面不持有可变状态。")
bullet("列表用 ListAdapter + DiffUtil 增量刷新；主题集中在 colors / dimens / styles 三件套（主色青绿 #2E7D6E、"
       "圆角圆角卡片、按钮水波纹）。")
bullet("首页：渐变头部 + 数据卡（总词数/今日到期/词库数）+ 渐变主按钮「开始复习」+ 功能宫格；列表卡片化；"
       "复习卡片可点击/左右滑动翻面；练习页顶部有进度条。")
bullet("BaseActivity 统一处理 Android 15 强制 edge-to-edge 的状态栏内边距。")
bullet("异常与空态：无词库、无到期词、读取失败、查词无结果都有明确提示和操作按钮（重试 / 去导入 / 再复习一轮）。")

# ================= 第 3 问 =================
q(3, "本 APP 哪部分功能需要联网？")
p("需要联网的功能有两个：① 在线查词：单词列表右上角点「查词」→ 输入英文单词 → 调用免费词典接口 "
  "dictionaryapi.dev 获取音标、释义、例句 → 一键「加入词库」；② 每日一词：首页「每日一词（联网）」卡片"
  "每天按日期取一个词，联网获取音标/释义/例句 → 点击「加入词库」。两者都使用 HTTP 请求，需要 INTERNET 权限，"
  "断网时会明确提示并可重试，不影响其他功能。")
p("其余功能全部离线可用，不需要网络：词库导入（用系统文件选择器 SAF 读本地 CSV，不申请存储权限）、"
  "复习队列与艾宾浩斯-Δ 算法、单词列表 / 详情、学习统计、练习模式（看词选义 / 听音拼写 / 例句填空）、"
  "每日提醒（WorkManager 本地调度）、桌面小组件、生词本 / 收藏、词库管理、单词与例句朗读（系统 TTS 本地合成，"
  "无英文语音包时会提示安装）。")
p("注：基础版（另一门课）不包含联网功能（无在线查词 / 每日一词），因此基础版完全不需要联网、也不申请网络权限。",
  size=9.5, color=GREY)

doc.save(OUT)
print("saved", OUT)
