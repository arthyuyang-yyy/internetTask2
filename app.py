from datetime import date

import streamlit as st

from notice_store import init_db, list_notices, save_notices, stats
from shu_crawler import crawl_notices


st.set_page_config(
    page_title="上大本科生事务信息雷达",
    page_icon="🎓",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2.2rem; padding-bottom: 3rem;}
    .hero {padding: 1.5rem 1.7rem; border-radius: 18px; color: white;
           background: linear-gradient(115deg, #173b72, #3269a8); margin-bottom: 1.2rem;}
    .hero h1 {margin: 0 0 .4rem 0; font-size: 2rem;}
    .hero p {margin: 0; opacity: .9; font-size: 1rem;}
    .notice-card {padding: 1rem 1.1rem; border: 1px solid #e7ebf1; border-radius: 12px;
                  margin: .55rem 0; background: white;}
    .notice-title {font-size: 1.06rem; font-weight: 650; margin-bottom: .45rem;}
    .notice-meta {color: #637083; font-size: .9rem;}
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
                inserted = save_notices(notices)
                st.session_state["crawl_message"] = (
                    f"本次读取 {len(notices)} 条，新增保存 {inserted} 条。"
                )
            except Exception as exc:
                st.session_state["crawl_message"] = f"采集失败：{exc}"
        st.rerun()

    st.caption("仅访问公开公告列表；每次采集最多 3 页，并在请求之间短暂等待。")
    crawl_message = st.session_state.get("crawl_message")
    if crawl_message:
        st.info(crawl_message)

total, latest_date, categories = stats()
metric1, metric2, metric3 = st.columns(3)
metric1.metric("已收录公告", total)
metric2.metric("最新公告日期", latest_date or "尚无数据")
metric3.metric("公告类别", len(categories))

st.divider()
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

st.subheader("公告列表")
st.caption(f"当前筛选出 {len(notices)} 条。公告内容与原文以学校网站为准。")

if not notices:
    st.info("数据库里还没有匹配公告。可以先在左侧点击“立即采集公开公告”。")
else:
    for notice in notices:
        published = notice["published_at"] or "日期未识别"
        st.markdown(
            f"""
            <div class="notice-card">
              <div class="notice-title"><a href="{notice['url']}" target="_blank">{notice['title']}</a></div>
              <div class="notice-meta">{published}　·　{notice['category']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
