# -*- coding: utf-8 -*-
"""按课程模板生成《开发文档》——单词记忆 App（增强版）。"""
import os
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

TEMPLATE = r"D:\Users\xwechat_files\wxid_w5wn0eanood122_6761\msg\file\2026-12\开发文档模板 (1).docx"
OUT = r"D:\dancijiyi\交付\项目报告-单词记忆App.docx"
IMG = r"D:\dancijiyi\素材"

TEAL = RGBColor(0x1F, 0x5F, 0x54)
GREY = RGBColor(0x6B, 0x72, 0x80)

doc = Document(TEMPLATE)

# 1) 清空正文（保留节属性与样式）
body = doc.element.body
for child in list(body):
    if child.tag == qn('w:sectPr'):
        continue
    body.remove(child)


def ensure_style(name, base='Heading 1', size=None, bold=True, color=None):
    try:
        st = doc.styles[name]
    except KeyError:
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles[base]
    if size:
        st.font.size = Pt(size)
    if bold is not None:
        st.font.bold = bold
    if color:
        st.font.color.rgb = color
    return st


ensure_style('Heading 2', base='Heading 1', size=14)
ensure_style('Heading 3', base='Heading 2', size=12)
doc.styles['Normal'].font.size = Pt(10.5)  # 小四 ≈ 五号偏大，正文用五号 10.5pt

_style_normal = doc.styles['Normal']


def set_run_font(run, name='宋体', size=None, bold=None, color=None, ascii_name=None):
    run.font.name = ascii_name or name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('w:eastAsia'))
    if ea is None:
        ea = OxmlElement('w:eastAsia')
        rPr.append(ea)
    ea.set(qn('w:val'), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def para(text='', style=None, size=10.5, bold=False, align=None,
         color=None, font='宋体', space_after=4, indent=False):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Cm(0.74)
    if text:
        r = p.add_run(text)
        set_run_font(r, font, size, bold, color)
    return p


def h1(text):
    p = doc.add_paragraph(style='Heading 1')
    r = p.add_run(text)
    set_run_font(r, '黑体', 16, True, TEAL, ascii_name='Arial')
    return p


def h2(text):
    p = doc.add_paragraph(style='Heading 2')
    r = p.add_run(text)
    set_run_font(r, '黑体', 13, True, TEAL, ascii_name='Arial')
    return p


def bullet(text, size=10.5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    r = p.add_run('• ' + text)
    set_run_font(r, '宋体', size)
    return p


def code(text):
    for line in text.strip('\n').split('\n'):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Cm(0.4)
        r = p.add_run(line if line else ' ')
        set_run_font(r, 'Consolas', 8.5, color=RGBColor(0x33, 0x33, 0x33), ascii_name='Consolas')
    return None


def table(rows, col_widths=None, header=True, size=9, header_size=9):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = t.cell(r_i, c_i)
            cell.text = ''
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(val))
            if header and r_i == 0:
                set_run_font(run, '黑体', header_size, True)
            else:
                set_run_font(run, '宋体', size)
    if col_widths:
        total = sum(col_widths)
        # 页面可用宽度约 15.2cm；超宽就整体缩放，避免表格溢出页边距
        scale = 14.4 / total if total > 14.4 else 1.0
        for row in t.rows:
            for i in range(min(len(col_widths), len(row.cells))):
                row.cells[i].width = Cm(col_widths[i] * scale)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def image(path, width_cm=8.0, caption=None):
    if not os.path.exists(path):
        para(f"（图片缺失：{os.path.basename(path)}）", size=9, color=GREY)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    if caption:
        para(caption, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, space_after=8)


def page_break():
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def add_toc():
    """静态目录：条目 + 右对齐点线制表符 + 页码（页码来自 make_report 生成后测量，见 toc_pages.json）。"""
    import json
    pages_file = r"D:\dancijiyi\交付\toc_pages.json"
    pages = {}
    if os.path.exists(pages_file):
        try:
            pages = json.load(open(pages_file, 'r', encoding='utf-8'))
        except Exception:
            pages = {}
    titles = [
        "1. 需求分析", "2. 系统设计", "3. 数据库设计", "4. 接口设计",
        "5. 关键功能实现", "6. 伴生模块设计（1 学分课程）", "7. 界面设计",
        "8. 测试", "9. 总结与展望", "10. 参考文献与附录",
    ]
    for t in titles:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.tab_stops.add_tab_stop(
            Cm(13.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = p.add_run(t)
        set_run_font(r, '宋体', 11)
        r2 = p.add_run('\t' + str(pages.get(t, '?')))
        set_run_font(r2, '宋体', 11)


def add_footer_page_numbers():
    """页脚：第 X 页 / 共 Y 页（PAGE / NUMPAGES 域，Word 打开自动计算）。"""
    sec = doc.sections[0]
    footer = sec.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('第 ')
    set_run_font(r, '宋体', 9)
    for instr, size in ((' PAGE ', 9), (' 页 / 共 ', 9), (' NUMPAGES ', 9), (' 页', 9)):
        if instr.strip() == '页 / 共':
            r = p.add_run(instr)
            set_run_font(r, '宋体', size)
            continue
        if instr.strip() == '页':
            r = p.add_run(instr)
            set_run_font(r, '宋体', size)
            continue
        run = p.add_run()
        set_run_font(run, '宋体', size)
        b = OxmlElement('w:fldChar'); b.set(qn('w:fldCharType'), 'begin')
        i = OxmlElement('w:instrText'); i.set(qn('xml:space'), 'preserve'); i.text = instr
        e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), 'end')
        run._r.append(b); run._r.append(i); run._r.append(e)


# ========================= 封面 =========================
for _ in range(3):
    para('')
para('开发文档', size=26, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, font='黑体', color=TEAL, space_after=2)
para('Android 课程设计', size=16, align=WD_ALIGN_PARAGRAPH.CENTER, font='黑体', space_after=18)
para('单词记忆 App', size=22, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, font='黑体', space_after=2)
para('基于艾宾浩斯-Δ 算法的离线单词记忆应用（增强版）', size=12,
     align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, space_after=26)

cover = table([
    ["项目", "内容"],
    ["课程名称", "Android 移动应用开发（增强版）"],
    ["项目题目", "单词记忆 App —— B4 主 App + P1 桌面小组件伴生模块"],
    ["作者", "（请填写姓名）"],
    ["学号", "（请填写学号）"],
    ["班级", "（请填写班级）"],
    ["指导教师", "（请填写）"],
    ["日期", "2026 年 12 月 20 日"],
], col_widths=[3.2, 11.0], size=10, header_size=10)
page_break()

# ========================= 目录 =========================
h1("目录")
add_toc()
page_break()

# ========================= 1 需求分析 =========================
h1("1. 需求分析")
h2("1.1 项目背景与目标")
para('单词记忆类的核心难题不是「有没有词库」，而是「今天该背哪些词」以及「怎么坚持下去」。'
     '市面上多数方案依赖账号与云同步，离线场景不可用；且复习排序靠用户自己安排，遗忘后没有补救。', indent=True)
para('本项目（增强版）的目标：做一个**纯离线可用的单词记忆 App**，用自研的艾宾浩斯-Δ 算法自动排出今日队列；'
     '再配一个桌面小组件（P1 伴生模块）让用户在桌面上一眼看到今日任务、并能一键标记「已复习」。', indent=True)
para('目标用户：准备四六级/考研的学生、需要碎片时间背单词的上班族。', indent=True)

h2("1.2 功能需求")
table([
    ["模块", "功能", "优先级"],
    ["词库导入", "CSV 文件导入（系统文件选择器，不申请存储权限）、失败精确到行号、去重/合并更新、手动添加单词", "高"],
    ["单词列表", "卡片化列表、前缀搜索、筛选（全部/今日到期/新词/已掌握/收藏）、行内朗读", "高"],
    ["单词详情", "音标、释义、例句与翻译、朗读单词与例句、记忆状态四宫格、复习历史、收藏、标记掌握", "高"],
    ["复习队列", "今日队列（优先级排序）、翻牌三档反馈、跳过、结算页、再复习一轮", "高"],
    ["复习算法", "艾宾浩斯-Δ：阶段表 5min→60d、四档反馈、难度系数、抖动、掌握判定、参数可配", "高（自选）"],
    ["桌面小组件", "2×2 展示今日待复习数与下一个词；点击进复习页；快捷「已复习」；四态占位", "高（P1）"],
    ["每日提醒", "每日 21:00 检查到期数并发通知；点击通知进复习页；通知权限降级", "中"],
    ["练习模式", "看词选义（4 选 1）、听音拼写、例句填空；不影响记忆排期", "中"],
    ["在线查词", "输入英文获取音标/释义/例句并一键入库（联网功能一）", "中"],
    ["每日一词（联网）", "首页卡片按日期取词 → 联网获取音标/释义/例句 → 点击写入当前词库（联网功能二）", "中"],
    ["学习统计", "今日/本周/累计复习数、正确率、掌握进度", "中"],
    ["生词本/词库管理", "收藏筛选；新建/切换/重命名/归档/彻底删除词库", "中"],
], col_widths=[2.6, 10.6, 1.6], size=9)

h2("1.3 非功能需求")
bullet("离线可用：除联网功能（在线查词 / 每日一词）外全部本地完成；断网不影响复习、导入、组件、提醒。")
bullet("性能：3000+ 词列表流畅滚动（RecyclerView + ListAdapter/DiffUtil）；导入 3755 行在一个事务批次内完成。")
bullet("数据安全：数据库 v1→v2→v3 手写迁移，关闭破坏性降级，升级不丢用户数据；导出 Room schema 校验。")
bullet("兼容性：minSdk 26 / targetSdk 37；统一处理 Android 15 强制沉浸式（edge-to-edge）的状态栏内边距。")
bullet("权限最小化：主导入路径用 SAF，不申请存储权限；通知权限被拒时降级为桌面小组件提醒。")
bullet("健壮性：全局崩溃兜底（写 crash.log + 下次启动提示）；Room SQL 由 KSP 编译期校验。")

h2("1.4 用户与使用场景")
bullet("场景 1：每天打开首页看到「今日待复习 12」，点「开始复习」，翻牌 → 三档反馈 → 结算。")
bullet("场景 2：批量导入四级 CSV（3755 行），失败行有行号提示；重复导入变成「更新」。")
bullet("场景 3：不想打开 App 时，在桌面小组件上看到还剩多少词，甚至直接点「已复习」过掉队首词。")

# ========================= 2 系统设计 =========================
page_break()
h1("2. 系统设计")
h2("2.1 总体架构")
para('采用 MVVM + 单向数据流，分四层：UI（Activity/ViewModel）→ 领域（Repository 接口、算法）→ 数据（Room/DAO、导入解析、队列引擎）→ 存储（SQLite）。'
     '模块依赖为单向：:app → :widget → :core-data → :core-domain。', indent=True)
image(f"{IMG}\\首页-词库3750词.png", 6.0, "图 2-1 首页（增强版）：渐变头部 + 数据卡 + 主 CTA + 功能宫格")

h2("2.2 模块划分")
table([
    ["模块", "职责", "优先级"],
    ["app", "主 App：7 个页面 + 练习页 + ViewModel + 导航", "P0"],
    ["widget", "P1 桌面小组件：AppWidget + RemoteViews + 快捷「已复习」", "P1"],
    ["core-data", "Room 8 张表、Repository 实现、CSV 解析器、复习队列引擎", "P0"],
    ["core-domain", "艾宾浩斯-Δ 调度器（纯 Kotlin，零 Android 依赖）", "P0"],
], col_widths=[2.4, 11.2, 1.8], size=9)
para('设计要点：app 层不接触 Room 类型（统一走 DataFactory / 领域接口）；widget 不引用 app 类，点击跳转用显式类名字符串；'
     'core-domain 可纯 JVM 单测（无需模拟器）。', indent=True)

h2("2.3 技术选型")
table([
    ["技术/库", "用途", "选择理由"],
    ["Kotlin", "开发语言", "空安全、协程、与 ViewModel/Flow 天然契合"],
    ["View + RecyclerView", "UI", "课程要求使用 View 体系（早期 Compose 方案已按课程要求变更）"],
    ["Room 2.8.5", "本地存储", "编译期校验 SQL；支持手写迁移；Flow 响应式查询"],
    ["ViewModel + StateFlow", "状态管理", "配置变更不丢状态；sealed UiState 穷尽状态"],
    ["Coroutines", "异步", "与 Room Flow、WorkManager 配合"],
    ["WorkManager 2.9.1", "定时任务", "每日提醒与小组件跨天归零，无需精确闹钟权限"],
    ["AppWidget + RemoteViews", "桌面小组件", "不依赖 Glance，和项目 View 体系一致"],
    ["KSP / 手写解析", "注解处理 / CSV 解析", "KSP 处理 Room 注解；CSV 手写状态机以支持行号报错"],
], col_widths=[3.4, 3.4, 8.8], size=9)

h2("2.4 数据流与关键类")
para('界面操作 → ViewModel 的 suspend 函数 → Repository（接口）→ Room DAO 写入 → Flow 发射变化 → UiState 重组 → 界面刷新。', indent=True)
bullet("DataFactory（core-data）：只暴露领域接口，隐藏 RoomDatabase 类型。")
bullet("WordRepository / ReviewQueueRepository / AlgorithmConfigRepository：领域契约。")
bullet("EbbinghausScheduler（core-domain）：纯函数式调度器，输入（state, quality）→ 输出新状态与间隔。")
bullet("RoomReviewQueueRepository：openQueue / observeQueue / answer / skip / replayToday。")

# ========================= 3 数据库设计 =========================
page_break()
h1("3. 数据库设计")
h2("3.1 ER 图")
para('关系：wordbook 1—N word；word 1—1 review_state（主键即 word_id）；word 1—N review_log；'
     'review_session 1—N queue_item，queue_item N—1 word；setting 与 import_record 独立。'
     '外键均 ON DELETE CASCADE，删除词库会级联清除其单词、状态、流水与队列项。', indent=True)
para('数据库版本 v3；迁移：v1→v2 新增 review_session / queue_item；v2→v3 给 word 增加 is_favorite 列。', indent=True)

h2("3.2 表结构")
tables_spec = [
    ("wordbook 词库", [
        ["字段", "类型", "约束", "说明"],
        ["id", "INTEGER", "PK", "自增主键"],
        ["name", "TEXT", "NOT NULL", "词库名称"],
        ["is_builtin", "INTEGER", "NOT NULL", "是否内置示例词库"],
        ["created_at", "INTEGER", "NOT NULL", "创建时间（epoch ms）"],
        ["archived_at", "INTEGER", "NULL", "非空 = 已归档（不删数据，统计保留）"],
    ]),
    ("word 单词", [
        ["字段", "类型", "约束", "说明"],
        ["id", "INTEGER", "PK", "自增主键"],
        ["book_id", "INTEGER", "FK→wordbook", "所属词库"],
        ["spelling / spelling_lower", "TEXT", "联合唯一", "(book_id, spelling_lower) 用于去重与搜索"],
        ["phonetic / meaning", "TEXT", "meaning NOT NULL", "音标 / 中文释义"],
        ["example / example_translation", "TEXT", "NULL", "例句 / 例句翻译"],
        ["is_favorite", "INTEGER", "NOT NULL DEFAULT 0", "v3 新增：收藏（生词本）"],
    ]),
    ("review_state 记忆状态（与 word 1:1）", [
        ["字段", "类型", "约束", "说明"],
        ["word_id", "INTEGER", "PK", "等于 word.id"],
        ["stage / ease_factor", "INTEGER / REAL", "NOT NULL", "阶段 0-9 / 难度系数（默认 2.50）"],
        ["lapse_count / review_count", "INTEGER", "NOT NULL", "遗忘次数 / 复习次数"],
        ["next_due_at", "INTEGER", "NOT NULL", "下次到期时间（索引列）"],
        ["is_mastered", "INTEGER", "NOT NULL", "是否已掌握"],
    ]),
    ("review_log 复习流水（只增）", [
        ["字段", "类型", "约束", "说明"],
        ["id", "INTEGER", "PK", "自增主键"],
        ["word_id / ...", "INTEGER", "NOT NULL", "词 id、previous/next stage、ease、interval_ms"],
        ["quality / duration_ms", "INTEGER", "NOT NULL", "反馈档位 0-3 / 作答耗时"],
        ["session_id", "TEXT", "NOT NULL", "会话 id（字符串）"],
        ["reviewed_at", "INTEGER", "NOT NULL", "复习时间"],
    ]),
    ("其余四张表", [
        ["表", "关键字段", "说明"],
        ["import_record", "book_id, file_name, format, total, inserted, updated, skipped, failed, status, created_at", "保存每次导入结果"],
        ["setting", "key, value", "键值配置，algo.* 存算法参数"],
        ["review_session", "id, date_key(唯一), started_at, ended_at, planned_count, answered_count, deferred_count, status", "一天一个会话"],
        ["queue_item", "id, session_id, word_id, position, status（PENDING/ANSWERED/SKIPPED）", "(session_id, word_id) 唯一"],
    ]),
]
for title, rows in tables_spec:
    para(title, size=10, bold=True, space_after=2)
    table(rows, col_widths=[3.2, 2.4, 3.0, 7.0], size=8.5, header_size=8.5)

# ========================= 4 接口设计 =========================
page_break()
h1("4. 接口设计")
h2("4.1 外部接口清单")
table([
    ["接口", "方法", "URL", "请求参数", "响应", "说明"],
    ["词典查询", "GET", "https://dictionaryapi.dev/api/v2/entries/en/{word}", "路径参数 word（英文单词）",
     "JSON 数组：音标、词性、英文释义、例句", "在线查词 / 每日一词共用；无需 API Key；404 表示查不到该词"],
], col_widths=[1.8, 1.0, 4.6, 2.4, 3.2, 3.0], size=8.5)
para('系统接口（无需网络）：SAF 文件选择（ACTION_OPEN_DOCUMENT）读取 CSV；NotificationManager 发送提醒；'
     'WorkManager 调度；AppWidgetManager 更新小组件；TextToSpeech 朗读。', indent=True, size=10)

h2("4.2 数据流与异常约定")
bullet("查询结果四态：Success / NotFound（404 查不到，提示检查拼写）/ Offline（UnknownHostException）/ Failed（带 HTTP 码）。")
bullet("网络超时：连接、读取各 6 秒；断网提示「网络不可用，复习/导入/小组件等功能仍离线可用」。")
bullet("数据库异常：全局崩溃兜底写 crash.log，下次启动弹「上次运行异常退出」；不自动重启，避免掩盖问题。")
bullet("导入异常：文件级错误（类型不支持、空文件、编码非 UTF-8）在解析前拦截；行级错误精确到行号。")

# ========================= 5 关键功能实现 =========================
page_break()
h1("5. 关键功能实现")
h2("5.1 功能一：CSV 词库导入")
para('实现思路：SAF 取到 URI 后用严格 UTF-8 解码，状态机解析 CSV（处理引号、转义、字段内换行、BOM、分隔符自动识别）；'
     '流式解析 + 每 200 行一个事务；按 (book_id, spelling_lower) 查重，存在则走「合并更新」，不存在则插入并初始化记忆状态。', indent=True)
code("""
// 合并语义：新文件中为空的列保留旧值（否则重导两列 CSV 会把音标/例句清空）
wordDao.update(
    existing.copy(
        spelling = spelling,
        spellingLower = spelling.lowercase(),
        phonetic = draft.phonetic?.trim()?.ifEmpty { null } ?: existing.phonetic,
        meaning = meaning,
        example = draft.example?.trim()?.ifEmpty { null } ?: existing.example,
        updatedAt = now.toEpochMilli(),
    ),
)
""")
image(f"{IMG}\\在线查词.png", 6.4, "图 5-1 在线查词（联网功能）：查询后一键加入词库")

h2("5.2 功能二：复习队列")
para('实现思路：建队时按 next_due_at ASC、lapse_count DESC、stage ASC、id ASC 从 SQL 取前 N 个到期词（N = 每日上限，可配置）；'
     '队列持久化在 review_session + queue_item，重启后可恢复；作答在一次事务里完成「更新状态 + 写流水 + 出队 + 会话计数」。', indent=True)
code("""
// 作答（RoomReviewQueueRepository.answer）：四步在同一事务
db.withTransaction {
    reviewDao.upsertState(nextState.toEntity())
    reviewDao.insertLog(log.toEntity())
    queueDao.setItemStatus(sessionId, wordId, QueueItemStatus.ANSWERED.name)
    queueDao.incrementAnswered(sessionId)
}
""")
image(f"{IMG}\\再复习一轮-重新开始.png", 5.6, "图 5-2 复习卡片：点击/左右滑动翻面，三档反馈")

h2("5.3 自定义业务逻辑 / 算法说明")
para('艾宾浩斯-Δ 算法（core-domain/EbbinghausScheduler）：阶段表 10 档（5min/30min/12h/1d/2d/4d/7d/15d/30d/60d）；'
     '四档反馈调整阶段与难度系数（不认识 −2/−0.20，模糊 −0.05，认识 +1/+0.05，熟练 +2/+0.10）；'
     '间隔 = 阶段基础值 × ease/2.5；ease 夹取 [1.3, 3.0]；间隔夹取 [5min, 180d]；掌握判定 = stage ≥ 8 且遗忘 ≤ 2。', indent=True)
para('三个自制约束（不是照抄 SM-2）：', bold=True, size=10)
bullet("mod = ease/2.5 只在 stage ≥ 2 生效（分钟级乘 1.1 没有意义）")
bullet("抖动 ±5% 只在 stage ≥ 4 生效（打散批量导入导致的到期尖峰）")
bullet("掌握同时看阶段与遗忘次数（反复忘的词不退出队列）")
image(f"{IMG}\\再复习一轮-结算页.png", 5.6, "图 5-3 结算页：词数、答对率、平均耗时、三档分布条")

h2("5.4 难点与解决方案")
table([
    ["难点", "问题", "解决思路", "结果"],
    ["唯一索引冲突", "当天复习完再来新词，再进复习页崩溃（UNIQUE date_key）", "重开当天会话并追加队列项（IGNORE 去重）", "修复，无崩溃"],
    ["Android 15 沉浸式", "targetSdk 37 强制 edge-to-edge，标题与按钮被状态栏压住、点不到", "BaseActivity 统一加 statusBars 内边距", "五个页面统一生效"],
    ["数据库迁移", "v2 老库升级到 v3 不能清数据", "手写 MIGRATION_2_3：ALTER TABLE ADD COLUMN DEFAULT 0；关闭破坏性降级", "升级后 3762 词完整保留"],
    ["导入合并语义", "两列 CSV 重导会把已补好的音标/例句清空", "更新改为「新值非空才覆盖」", "修复，数据不丢"],
    ["一轮复习完无法再练", "算法把到期时间推后，当天无词可复习", "新增「再复习一轮」：重置当天会话队列项", "可反复练"],
    ["朗读音量小", "TTS 走媒体流，媒体音量低时听不清", "朗读前自动抬到 80% + 声明媒体/语音属性", "实测 6→12（满值 15）"],
    ["崩溃兜底", "启动崩溃后用户无感知", "写 crash.log，下次启动弹「上次运行异常退出」", "可定位、不掩盖问题"],
], col_widths=[2.6, 4.4, 5.0, 3.0], size=8.5)

h2("5.5 联网功能：在线查词与每日一词")
para('在线查词：单词列表右上角「查词」→ 输入英文单词 → 通过 https://dictionaryapi.dev 获取音标、英文释义与例句 → 一键加入词库。'
     '每日一词：首页「每日一词（联网）」卡片按「一年中的第几天」从内置 30 词中选一个，联网获取音标/释义/例句后显示，'
     '点击卡片即可写入当前词库（重复按拼写去重）。', indent=True)
bullet("联网实现：HttpURLConnection + org.json，IO 协程执行，连接/读取各 6 秒超时；不引入第三方网络库。")
bullet("异常处理：区分 NotFound(404) / Offline(UnknownHostException) / Failed(HTTP 码)，断网时明确提示并可点击重试。")
bullet("权限：需要 INTERNET 权限；其余功能全部离线可用。")

# ========================= 6 伴生模块设计 =========================
page_break()
h1("6. 伴生模块设计（1 学分课程）")
h2("6.1 模块定位与与主 App 的关系")
para('widget 模块是 P1 伴生模块（桌面小组件）：让用户不打开 App 就能知道「今天还剩多少词」，并能一键标记当前词「已复习」。'
     '它与主 App 一起打包在同一个 APK 中（library manifest 需被 app 依赖才会合并）。', indent=True)
para('依赖方向：:app → :widget → :core-data → :core-domain。widget 不引用 app 的任何类，点击跳转用显式类名字符串常量。', indent=True)

h2("6.2 实现要点")
bullet("2×2（110dp）布局，targetCellWidth/Height=2，可横竖拉伸；仅 LinearLayout + TextView（RemoteViews 限制）。")
bullet("四态渲染：有到期词 / 今日已完成 / 还没有词库 / 读取失败；三种非正常态都保持可点击。")
bullet("onUpdate 在主线程且有约 10 秒预算：用 goAsync() + IO 协程查库，finally 必调 finish()，异常时渲染兜底视图。")
bullet("刷新链路：① 系统 onUpdate（30 分钟兜底）② App 启动 ③ 主 App 写库后 WidgetSync.notifyDataChanged() 实时刷新 ④ WorkManager 每日 00:05 跨天归零。")

h2("6.3 与主 App 的数据互通")
para('同一进程、同一个 Room 单例、同一份 db 文件：组件通过 DataFactory.wordRepository(context, clock) 读取数据，'
     '不需要 ContentProvider / AIDL。首页提供「小组件数据自检」按钮：对比 observeDueCount 与各词库 dueCount 求和，两者必须相等。', indent=True)

# ========================= 7 界面设计 =========================
page_break()
h1("7. 界面设计")
h2("7.1 页面清单")
table([
    ["页面", "功能", "配图"],
    ["首页", "今日待复习数、词库概况、统计卡、开始复习、功能宫格、入口", "图 2-1"],
    ["单词列表", "卡片化、搜索（前缀防抖）、5 种筛选、行内朗读、收藏星标", "见图 7-1 左"],
    ["单词详情", "音标、释义、例句、朗读、状态四宫格、复习历史、收藏、标记掌握", "图 7-1 右"],
    ["复习页 / 结算页", "翻牌、三档反馈、进度、结算统计、再复习一轮", "图 5-2 / 5-3"],
    ["练习模式", "看词选义 / 听音拼写 / 例句填空；进度条、答对显示", "图 7-2"],
    ["导入页", "选择 CSV / 用示例文件 / 手动添加；结果与失败明细", "—"],
    ["算法参数 / 每日提醒", "每日上限滑块 20-200、抖动开关；提醒开关与权限流程", "—"],
    ["学习统计", "今日/本周/累计、正确率、掌握进度、口径说明", "图 7-3"],
    ["词库管理", "新建/切换/重命名/归档/恢复/彻底删除", "图 7-4"],
], col_widths=[3.0, 9.4, 2.0], size=9)
image(f"{IMG}\\生词本-收藏筛选.png", 5.2, "图 7-1 左 单词列表（卡片化 + 收藏筛选）")
image(f"{IMG}\\生词本-详情收藏按钮.png", 5.2, "图 7-1 右 单词详情（收藏按钮）")

h2("7.2 页面与状态说明")
para('所有页面均为全状态 UI，使用 sealed interface 穷尽四态：', indent=True)
bullet("列表页：Loading / 无词库 / 词库空 / 筛选无结果 / Error / Content。")
bullet("详情页：Loading / NotFound（词已删除，自动返回）/ Error / Content（历史为空子态）。")
bullet("复习页：Loading / NoDue（无到期词，可「再复习一轮」）/ Error / Answering（正/背面）/ Finished。")
bullet("导入页：IDLE / READY / IMPORTING / DONE / ERROR（四类文件级错误）。")
image(f"{IMG}\\练习-例句填空.png", 5.2, "图 7-2 例句填空模式（新的练习页）")
image(f"{IMG}\\学习统计.png", 5.2, "图 7-3 学习统计页")
image(f"{IMG}\\词库管理页.png", 5.2, "图 7-4 词库管理页")

# ========================= 8 测试 =========================
page_break()
h1("8. 测试")
h2("8.1 测试环境")
bullet("设备：Android 模拟器 Medium_Phone_API_37.0（sdk_gphone64_x86_64，Android 15/API 37）")
bullet("工具链：JDK 25 / Gradle 9.6.0 / AGP 9.4.0 / Kotlin 2.3.21 / KSP 2.3.13")
bullet("测试手段：单元测试（JUnit）+ 模拟器端到端实测 + 全流程静态走查")
bullet("单元测试：24 个（算法 11 + CSV 解析 9 + 提醒定时 4），全部通过")

h2("8.2 测试用例与结果")
table([
    ["编号", "测试项", "输入", "预期", "实际", "结论"],
    ["T-1", "首次启动种子数据", "首次打开 App", "自动生成示例词库 12 词", "12 词，首页显示", "通过"],
    ["T-2", "CSV 导入", "导入 3755 行 cet4-extra.csv", "新增 3750 / 更新 5 / 失败 0", "与预期一致", "通过"],
    ["T-3", "重复导入去重", "同一含例句文件再导", "更新 50 / 新增 0", "与预期一致", "通过"],
    ["T-4", "前缀搜索", "输入 seren", "只显示 serendipity", "符合", "通过"],
    ["T-5", "坏行定位", "导入含 3 类坏行文件", "失败 3 并给出行号原因", "失败行明细正确", "通过"],
    ["T-6", "复习三档反馈", "翻牌后点「认识」", "阶段+1、进度+1、写流水", "符合", "通过"],
    ["T-7", "复习完再练", "结算页点「再复习一轮」", "进度归零，回到第一张卡", "已答 0 / 计划 12", "通过"],
    ["T-8", "小组件数据一致", "首页「数据自检」", "observeDueCount == 各词库求和", "一致", "通过"],
    ["T-9", "在线查词", "输入 serendipity 回车", "返回音标+释义，可加入词库", "入库后 397→398", "通过"],
    ["T-10", "崩溃修复验证", "旧包启动崩溃的同一路径", "启动进入首页、无崩溃", "正常进入", "通过"],
], col_widths=[1.1, 3.0, 3.4, 4.2, 3.0, 1.2], size=8.5)

h2("8.3 缺陷记录与修复")
table([
    ["编号", "缺陷描述", "根因", "修复", "提交"],
    ["B-1", "当天复习完再来新词崩溃", "date_key 唯一索引冲突", "重开会话追加队列项", "第14阶段"],
    ["B-2", "启动闪退（NPE）", "dueNow 属性初始化访问未 attach 的 application", "改为 by lazy", "fix(crash)"],
    ["B-3", "列表标题被状态栏压住、按钮点不到", "API 37 强制 edge-to-edge", "BaseActivity 加状态栏内边距", "feat(lookup)"],
    ["B-4", "重导两列 CSV 清空原有音标/例句", "更新时 null 覆盖非 null", "改为新值非空才覆盖", "feat(example)"],
    ["B-5", "朗读声音小", "媒体音量低 + 音频属性未声明", "朗读前抬到 80% + 声明 USAGE_MEDIA/SPEECH", "fix(tts)"],
    ["B-6", "快捷已复习拉低平均耗时", "duration_ms=0 参与 AVG", "统计加 duration_ms > 0", "第14阶段"],
    ["B-7", "答疑按钮「重试」从未显示", "状态里未设置可见性", "按状态统一显示", "fix(review)"],
], col_widths=[1.1, 3.6, 4.2, 4.4, 1.8], size=8.5)
image(f"{IMG}\\练习-看词选义.png", 5.0, "图 8-1 练习模式·看词选义（答对变绿 / 答错变红）")

# ========================= 9 总结与展望 =========================
page_break()
h1("9. 总结与展望")
para('本项目的核心收获：', bold=True, size=10)
bullet("四项必做（导入、列表/详情、复习队列）与三项必做（词库导入、复习队列、桌面小组件）全部完成，并实现了自选算法。")
bullet("用一条完整的业务闭环贯穿：导入 → 队列 → 作答 → 记忆更新 → 小组件同步 → 每日提醒。")
bullet("工程化：模块化架构、数据库三次版本迁移、全状态 UI、权限降级、崩溃兜底、24 个单元测试。")
para('不足与后续：', bold=True, size=10)
bullet("例句数据仅部分词有（需导入含 example 列的 CSV）；在线查词只有英文释义（无中文翻译）。")
bullet("提醒时间固定 21:00，未做深色模式；无 UI 自动化测试。")
bullet("可继续做：每日新词配额、打卡日历/连续天数、云同步（需账号体系）。")

# ========================= 10 参考文献与附录 =========================
page_break()
h1("10. 参考文献与附录")
para('参考文献', bold=True, size=10)
bullet("[1] Android Developers. Room documentation, WorkManager, AppWidget, TextToSpeech 官方文档.")
bullet("[2] 艾宾浩斯（H. Ebbinghaus）.《记忆》/ 遗忘曲线相关研究.")
bullet("[3] 本项目 docs/ 目录下的需求规格、数据库设计、技术选型、测试用例等文档.")
para('附录', bold=True, size=10)
bullet("Git 仓库地址：https://github.com/wajjsajdkadada/wajjsajd")
bullet("基础版（另一门课程）：D:\\dancijiyi-basic，包名 com.dancijiyi.basic")
bullet("基础版与增强版差异见《基础版说明》——基础版删除了桌面小组件、在线查词 / 每日一词、练习模式、学习统计、词库管理。")
para('代码问答卷（摘要）', bold=True, size=10)
para('Q1 数据存储：本地 Room/SQLite 共 8 张表（wordbook、word、review_state、review_log、import_record、setting、review_session、queue_item）；'
     'v1→v2→v3 手写迁移，不清用户数据；Flow 响应式查询；纯离线。', indent=True, size=10)
para('Q2 UI 设计：原生 View + RecyclerView；MVVM + StateFlow + sealed UiState 全状态；统一主题（青绿、圆角、水波纹）；'
     'BaseActivity 统一处理 Android 15 状态栏内边距。', indent=True, size=10)
para('Q3 联网部分：联网功能有两个——① 在线查词（列表右上角「查词」，dictionaryapi.dev）；'
     '② 每日一词（首页卡片按日期取词，联网获取音标/释义/例句后写入当前词库）。'
     '其余全部离线（导入、复习、算法、统计、练习、提醒、小组件、朗读）。', indent=True, size=10)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
add_footer_page_numbers()
doc.save(OUT)
print("saved", OUT)
