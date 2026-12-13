# 上大本科生事务信息雷达

一个 Python 爬虫应用：采集上海大学本科生院公开通知列表，将公告保存到 SQLite，并通过 Streamlit 提供搜索、类别筛选和近一年筛选。

## 项目目标

- 学习使用 HTTP 请求获取公开网页，并用 BeautifulSoup 解析 HTML。
- 将抓取到的公告结构化后存入 SQLite，使用公告链接去重。
- 提供可交互的公告查询界面，按标题关键词、类别和日期筛选。
- 使用 Git 记录开发过程，并如实记录 AI 辅助情况。

## 功能

- 手动启动公告采集，每次最多读取 3 个列表页。
- 提取公告标题、发布日期和原文链接。
- 根据标题关键词自动归类为课程与教学、竞赛与活动、奖助与评优、出国与交流或其他通知。
- 在本地 SQLite 数据库中保存并去重。
- 搜索标题、按类别筛选、筛选近一年公告。
- 点击标题打开学校官网原文。
- 将当前筛选结果导出为 UTF-8 CSV，可用表格软件打开。
- 查看公告分类数量和最近 12 个有公告月份的发布日期统计图。
- 主页优先展示搜索、筛选与公告卡片；统计图表收在可展开区域。

## 数据来源

- 上海大学本科生院通知公告：<https://bksy.shu.edu.cn/index/tzgg.htm>

本程序只读取公开列表页，不登录、不提交表单、不绕过访问限制。默认只采集 1 页，界面允许最多采集 3 页，并在页面请求之间等待 1 秒。公告内容及其解释以学校官网为准。

## 运行方式

需要 Python 3.10 或更高版本。

```powershell
cd D:\Internet教程\作业二\internetTask2
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

浏览器打开 Streamlit 显示的本地地址，通常是 `http://localhost:8501`。首次运行后，数据库会自动创建在 `data/notices.sqlite3`。

若 PowerShell 阻止激活虚拟环境，可改用：

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

## 目录结构

```text
internetTask2/
├── app.py             # Streamlit 用户界面
├── shu_crawler.py     # 网页请求、解析、分页与分类
├── notice_store.py    # SQLite 建表、保存、搜索和统计
├── requirements.txt   # Python 依赖
├── README.md          # 项目说明
└── AI_USAGE.md        # AI 使用声明
```

## AI 使用说明

本项目在规划、代码编写与修改、界面调整和文档整理过程中使用了 AI 辅助。具体文件范围、采用情况及人工核对事项见 [AI_USAGE.md](AI_USAGE.md)。作者应在提交前运行项目、检查采集结果，并确保能够解释相关代码。

## 当前范围与后续方向

当前版本只处理本科生院的公开通知列表，类别由可解释的关键词规则生成。后续可以增加详情页内容抓取、截止日期提示和关键词订阅；这些功能需要先逐项确认页面结构与数据质量。
