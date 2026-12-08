import streamlit as st
import pandas as pd
from datetime import date

st.set_page_config(page_title="Amazon 产品情报工作台", page_icon="📦", layout="wide")

st.title("📦 Amazon 产品情报工作台")
st.caption("MVP 第一版｜选品分析 · 竞品分析 · 美国知识产权初筛")
st.warning("重要：本工具是研究与决策辅助工具，不构成法律意见。当前版本不自动抓取 Amazon，也不自动确认专利侵权。请使用有权访问的数据，并对关键结论进行人工核验。")

tab1, tab2, tab3, tab4 = st.tabs(["选品评分", "竞品分析", "知识产权初筛", "项目说明"])

with tab1:
    st.subheader("产品机会评估")
    c1, c2, c3 = st.columns(3)
    with c1:
        product = st.text_input("产品名称", placeholder="例如：wooden yarn holder")
        asin = st.text_input("Amazon ASIN（可选）")
        price = st.number_input("目标售价（USD）", min_value=0.0, value=29.99, step=1.0)
    with c2:
        monthly_sales = st.number_input("预估月销量", min_value=0, value=300, step=10)
        review_count = st.number_input("主要竞品评论数（参考）", min_value=0, value=500, step=10)
        landed_cost = st.number_input("单件到岸成本（USD）", min_value=0.0, value=8.0, step=0.5)
    with c3:
        fba_fee = st.number_input("FBA 配送费（估算 USD）", min_value=0.0, value=4.5, step=0.25)
        referral_pct = st.number_input("平台佣金比例（%）", min_value=0.0, max_value=100.0, value=15.0, step=0.5)
        ad_pct = st.number_input("广告及其他可变成本比例（%）", min_value=0.0, max_value=100.0, value=10.0, step=0.5)

    referral = price * referral_pct / 100
    ads = price * ad_pct / 100
    profit = price - landed_cost - fba_fee - referral - ads
    margin = profit / price * 100 if price else 0
    demand_score = min(100, monthly_sales / 10)
    competition_score = max(0, 100 - review_count / 20)
    margin_score = max(0, min(100, margin * 2))
    opportunity = round(demand_score * .35 + competition_score * .25 + margin_score * .40)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("估算单件贡献利润", f"${profit:,.2f}")
    m2.metric("估算贡献利润率", f"{margin:.1f}%")
    m3.metric("需求指标分（示意）", f"{demand_score:.0f}/100")
    m4.metric("机会分（示意）", f"{opportunity}/100")
    st.caption("评分仅为 MVP 示例算法，不是市场事实或投资建议。真实使用前应加入数据来源、时间戳、类目基准和可配置权重。")
    if st.button("保存本次产品评估"):
        row = pd.DataFrame([{
            "日期": str(date.today()), "产品": product, "ASIN": asin, "售价USD": price,
            "月销量估算": monthly_sales, "竞品评论数参考": review_count,
            "到岸成本USD": landed_cost, "FBA费USD": fba_fee,
            "贡献利润USD": round(profit, 2), "贡献利润率%": round(margin, 1),
            "示意机会分": opportunity
        }])
        path = Path("data/product_assessments.csv")
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            row.to_csv(path, mode="a", header=False, index=False)
        else:
            row.to_csv(path, index=False)
        st.success("已保存到当前应用的数据文件。云端重启或重新部署时，文件可能不会持久保存；正式版应迁移到数据库。")

with tab2:
    st.subheader("竞品对比")
    st.write("逐行录入或上传 CSV。建议至少记录 ASIN、价格、评分、评论数、月销量估算和产品卖点。")
    uploaded = st.file_uploader("上传竞品 CSV", type=["csv"])
    if uploaded:
        try:
            df = pd.read_csv(uploaded)
            st.dataframe(df, use_container_width=True)
            numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
            if numeric_cols:
                st.download_button("下载清洗后的 CSV", df.to_csv(index=False).encode("utf-8-sig"), "competitor_analysis.csv", "text/csv")
        except Exception as e:
            st.error(f"无法读取 CSV：{e}")
    else:
        st.info("尚未上传数据。你可以先下载模板，填写后再上传。")
        template = pd.DataFrame([
            {"ASIN":"B000000001","产品名称":"竞品示例A","价格USD":29.99,"评分":4.5,"评论数":320,"月销量估算":250,"核心卖点":"示例卖点"},
            {"ASIN":"B000000002","产品名称":"竞品示例B","价格USD":24.99,"评分":4.2,"评论数":180,"月销量估算":190,"核心卖点":"示例卖点"}
        ])
        st.download_button("下载竞品 CSV 模板", template.to_csv(index=False).encode("utf-8-sig"), "competitor_template.csv", "text/csv")

with tab3:
    st.subheader("美国知识产权风险初筛")
    st.write("先记录产品特征与检索证据，再进行人工审查。搜索结果命中不等于侵权；未命中也不代表没有风险。")
    product_desc = st.text_area("产品结构、功能、外观和材料描述", height=110)
    patent_hits = st.text_area("相关专利/公开申请：专利号、标题、链接、状态（如有）", height=100)
    trademark_hits = st.text_area("商标检索记录：名称、注册号、类别、状态（如有）", height=80)
    copyright_notes = st.text_area("图片、图案、包装、说明书等版权注意事项", height=80)
    trade_dress = st.text_area("包装与整体商品外观（Trade Dress）观察", height=80)
    st.markdown("**初筛检查清单**")
    checks = {
        "已检查产品名称和品牌词的美国商标": st.checkbox("商标检索已完成"),
        "已检索相似外观设计专利并查看附图": st.checkbox("外观设计专利检索已完成"),
        "已检查相关实用专利权利要求": st.checkbox("实用专利权利要求已初步检查"),
        "已核查专利法律状态及权利人": st.checkbox("法律状态与权利人已核查"),
        "已检查图片、图案、包装素材授权": st.checkbox("图片及包装版权来源已核查"),
    }
    st.caption("官方检索入口：USPTO Patent Center / Patent Public Search、USPTO Trademark Search、美国 Copyright Public Records。建议保存检索日期、检索式、来源链接和截图。")
    if st.button("生成初筛记录"):
        st.subheader("初筛记录")
        st.write("产品描述：", product_desc or "未填写")
        st.write("专利线索：", patent_hits or "未填写")
        st.write("商标线索：", trademark_hits or "未填写")
        st.write("版权备注：", copyright_notes or "未填写")
        st.write("Trade Dress 观察：", trade_dress or "未填写")
        st.write("检查清单：", checks)
        st.info("当前版本不自动给出“安全/侵权”结论。请由具备资质的美国知识产权律师结合权利要求、专利附图、法律状态和具体产品进行分析。")

with tab4:
    st.subheader("当前版本范围")
    st.markdown("""
- 已实现：产品机会基础计算、竞品 CSV 上传/模板、知识产权初筛记录界面。
- 尚未实现：Amazon 实时数据接入、自动专利检索、图像相似度检索、账号系统、持久化云数据库。
- 下一步：连接合规数据源；增加证据留档；接入数据库；再做自动化报告。
""")
    st.subheader("数据质量要求")
    st.markdown("""
每条外部数据都应记录：来源、抓取/取得日期、ASIN或专利号、币种、估算/实测属性、使用权限。
""")
