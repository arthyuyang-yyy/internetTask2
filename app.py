import csv
import io
from datetime import date

import streamlit as st

from notice_store import (
    category_stats,
    init_db,
    list_notices,
    monthly_stats,
    save_notices,
    stats,
)
from shu_crawler import crawl_notices


st.set_page_config(
    page_title="上大本科生事务信息雷达",
    page_icon="🎓",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {background: #f6f8fc;}
    .block-container {max-width: 1120px; padding-top: 1.6rem; padding-bottom: 3rem;}
    .hero {padding: 1.35rem 1.6rem; border-radius: 18px; color: white;
           background: linear-gradient(115deg, #173b72, #3978b8); margin-bottom: 1rem;
           box-shadow: 0 10px 28px rgba(23, 59, 114, .14);}
    .hero h1 {margin: 0 0 .35rem 0; font-size: 1.9rem; letter-spacing: .01em;}
    .hero p {margin: 0; color: rgba(255,255,255,.86); font-size: .98rem;}
    div[data-testid="stMetric"] {background: white; border: 1px solid #e7edf5;
           border-radius: 14px; padding: .8rem 1rem; box-shadow: 0 3px 12px rgba(22,48,80,.04);}
    div[data-testid="stVerticalBlockBorderWrapper"] {border-color: #e5ebf3; border-radius: 14px;}
    .stButton > button, .stLinkButton > a {border-radius: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()

st.markdown(
    """
    <div class="hero">
      <h1>🎓 上大本科生事务信息雷达</h1>
      <p>汇集本科生院公开通知，按关键词快速查找课程、竞赛、考试与学分信息。</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("公告采集")
    page_limit = st.slider("采集列表页数", min_value=1, max_value=3, value=1)
    if st.button("立即采集公开公告", type="primary", use_container_width=True):
        with st.spinner("正在读取上海大学本科生院公开公告…"):
            try:
                notices = crawl_notices(max_pages=page_limit)
                inserted, updated = save_notices(notices)
                st.session_state["crawl_message"] = (
                    f"本次读取 {len(notices)} 条，新增 {inserted} 条，更新 {updated} 条。"
                )
            except Exception as exc:
                st.session_state["crawl_message"] = f"采集失败：{exc}"
        st.rerun()

    st.caption("仅访问公开公告列表；每次采集最多 3 页，并在请求之间短暂等待。")
    crawl_message = st.session_state.get("crawl_message")
    if crawl_message:
        st.info(crawl_message)

total, latest_date, categories = stats()
search_col, category_col, date_col = st.columns([2.2, 1, 1])
with search_col:
    keyword = st.text_input("搜索公告", placeholder="例如：选课、竞赛、学分认定")
with category_col:
    available_categories = ["全部类别", *categories]
    selected_category = st.selectbox("类别", available_categories)
with date_col:
    only_recent = st.checkbox("只看近一年", value=False)

min_date = date.today().replace(year=date.today().year - 1)
notices = list_notices(
    keyword=keyword,
    category=None if selected_category == "全部类别" else selected_category,
    since=min_date.isoformat() if only_recent else None,
)

metric1, metric2, metric3 = st.columns(3)
metric1.metric("已收录公告", total)
metric2.metric("最新公告日期", latest_date or "尚无数据")
metric3.metric("公告类别", len(categories))

st.subheader("公告列表")
st.caption(f"当前筛选出 {len(notices)} 条。公告内容与原文以学校网站为准。")

if notices:
    csv_buffer = io.StringIO(newline="")
    writer = csv.DictWriter(
        csv_buffer,
        fieldnames=["标题", "发布日期", "分类", "原文链接"],
    )
    writer.writeheader()
    for notice in notices:
        writer.writerow(
            {
                "标题": notice["title"],
                "发布日期": notice["published_at"] or "",
                "分类": notice["category"],
                "原文链接": notice["url"],
            }
        )
    st.download_button(
        "下载当前筛选结果（CSV）",
        data="\ufeff" + csv_buffer.getvalue(),
        file_name=f"shu_notices_{date.today().isoformat()}.csv",
        mime="text/csv; charset=utf-8",
    )

if not notices:
    st.info("数据库里还没有匹配公告。可以先在左侧点击“立即采集公开公告”。")
else:
    for notice in notices:
        published = notice["published_at"] or "日期未识别"
        with st.container(border=True):
            title_col, action_col = st.columns([5, 1.15])
            with title_col:
                st.markdown(f"**{notice['title']}**")
                st.caption(f"{published}　·　{notice['category']}")
            with action_col:
                st.link_button("查看原文 ↗", notice["url"], use_container_width=True)

with st.expander("查看数据统计", expanded=False):
    st.subheader("通知统计")
    chart_col1, chart_col2 = st.columns(2)
    category_counts = category_stats()
    monthly_counts = monthly_stats()
    with chart_col1:
        st.caption("按通知分类")
        if category_counts:
            st.bar_chart({"通知数量": category_counts})
        else:
            st.info("采集通知后显示分类统计。")
    with chart_col2:
        st.caption("按发布日期统计（最近 12 个有公告的月份）")
        if monthly_counts:
            st.bar_chart({"通知数量": monthly_counts})
        else:
            st.info("目前没有可用于月份统计的发布日期。")
