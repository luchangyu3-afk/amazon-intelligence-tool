import streamlit as st
import pandas as pd
import sqlite3
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "amazon_intelligence.db"

st.set_page_config(page_title="Amazon 产品情报工作台", page_icon="📦", layout="wide")

def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        asin TEXT, product_name TEXT, payload TEXT NOT NULL
    )""")
    return conn

def valid_asin(value):
    value = (value or "").strip().upper()
    return value if re.fullmatch(r"[A-Z0-9]{10}", value) else ""

def save_record(asin, name, payload):
    conn = db()
    conn.execute("INSERT INTO analyses(created_at, asin, product_name, payload) VALUES(?,?,?,?)",
                 (datetime.now(timezone.utc).isoformat(timespec="seconds"), asin, name, json.dumps(payload, ensure_ascii=False)))
    conn.commit()
    conn.close()

def records():
    conn = db()
    df = pd.read_sql_query("SELECT id, created_at, asin, product_name, payload FROM analyses ORDER BY id DESC", conn)
    conn.close()
    return df

def money(x):
    return f"${x:,.2f}"

st.title("📦 Amazon 产品情报工作台")
st.caption("第二版｜ASIN 工作台 · 选品利润模型 · 竞品数据分析 · 美国知识产权检索辅助")
st.warning("数据与法律边界：本工具不会绕过 Amazon 登录或抓取限制。ASIN 本身不能可靠推导销量、评论、实时价格；自动数据接入需要获批的 Amazon SP-API 或合规第三方数据服务及其凭证。IP 检索结果不是法律意见，未检索到不代表无风险。")

tabs = st.tabs(["ASIN 分析入口", "选品与利润", "竞品分析", "美国 IP 初筛", "历史记录与导出", "接入说明"])

with tabs[0]:
    st.subheader("从一个 ASIN 建立分析档案")
    c1, c2 = st.columns([1, 2])
    with c1:
        asin_input = st.text_input("Amazon 美国站 ASIN", placeholder="例如 B0XXXXXXXX")
        asin = valid_asin(asin_input)
        if asin_input and not asin:
            st.error("ASIN 应为 10 位字母或数字，请检查输入。")
        if asin:
            st.success(f"ASIN 格式正确：{asin}")
            st.link_button("打开 Amazon 商品页", f"https://www.amazon.com/dp/{asin}")
            st.link_button("用该 ASIN 搜索 Google", f"https://www.google.com/search?q={quote(asin + ' Amazon product')}")
    with c2:
        product_name = st.text_input("产品名称（可先留空）", placeholder="例如 Wooden Yarn Holder")
        notes = st.text_area("初步观察 / 目标市场 / 产品差异化想法", height=105)
    st.markdown("**ASIN 可用数据录入**")
    st.caption("如果你有权使用的数据服务导出 CSV，可在竞品分析页导入；这里不要把 ASIN 当成销量数据。")
    st.info("当前此页会建立分析入口和检索链接；不会伪造销量、BSR、价格或评论数。要实现真正自动读取商品目录数据，需要配置 Amazon SP-API（见“接入说明”）。")

with tabs[1]:
    st.subheader("选品评分与利润测算")
    st.caption("可用 ASIN 页面带入识别信息；市场数据仍需来自授权数据源或你的实测记录。")
    a,b,c = st.columns(3)
    with a:
        name = st.text_input("产品名称", value=product_name if 'product_name' in locals() else "")
        asin_for_calc = st.text_input("ASIN（可选）", value=asin if 'asin' in locals() and asin else "")
        price = st.number_input("目标售价 USD", min_value=0.0, value=29.99, step=0.5)
        landed = st.number_input("单件到岸成本 USD", min_value=0.0, value=8.0, step=0.5)
    with b:
        monthly_sales = st.number_input("月销量估算", min_value=0, value=300, step=10)
        sales_source = st.selectbox("销量数据属性", ["人工估算", "第三方工具估算", "Seller Central 实际数据", "未知 / 未验证"])
        fba = st.number_input("FBA 配送费 USD", min_value=0.0, value=4.5, step=0.25)
        referral_pct = st.number_input("平台佣金比例 %", min_value=0.0, max_value=100.0, value=15.0, step=0.5)
    with c:
        competitor_reviews = st.number_input("竞品评论数参考", min_value=0, value=500, step=10)
        ad_pct = st.number_input("广告及其他可变成本比例 %", min_value=0.0, max_value=100.0, value=10.0, step=0.5)
        misc = st.number_input("其他单件成本 USD（退货/包装等）", min_value=0.0, value=0.0, step=0.25)
        target_margin = st.number_input("目标利润率 %", min_value=0.0, max_value=100.0, value=20.0, step=1.0)
    referral = price * referral_pct / 100
    ads = price * ad_pct / 100
    profit = price - landed - fba - referral - ads - misc
    margin = profit / price * 100 if price else 0
    breakeven = (landed + fba + misc) / (1 - (referral_pct + ad_pct)/100) if (referral_pct + ad_pct) < 100 else 0
    demand_score = min(100, monthly_sales / 10)
    competition_score = max(0, min(100, 100 - competitor_reviews / 20))
    margin_score = max(0, min(100, margin * 2))
    opportunity = round(demand_score * .35 + competition_score * .25 + margin_score * .40)
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("单件贡献利润", money(profit))
    m2.metric("贡献利润率", f"{margin:.1f}%")
    m3.metric("盈亏平衡售价", money(breakeven))
    m4.metric("示意机会分", f"{opportunity}/100")
    if margin < 0:
        st.error("按当前输入，单件贡献利润为负。")
    elif margin < target_margin:
        st.warning(f"当前利润率低于目标值 {target_margin:.1f}%。")
    else:
        st.success("当前利润率达到你设定的目标值。")
    st.caption(f"销量来源标记：{sales_source}。机会分只是透明的示意权重，不是市场预测。")
    if st.button("保存选品分析", type="primary"):
        payload = {"price":price,"landed_cost":landed,"monthly_sales":monthly_sales,"sales_source":sales_source,
                   "fba_fee":fba,"referral_pct":referral_pct,"ad_pct":ad_pct,"other_cost":misc,
                   "competitor_reviews":competitor_reviews,"profit":round(profit,2),"margin":round(margin,2),
                   "breakeven":round(breakeven,2),"opportunity_score":opportunity}
        save_record(valid_asin(asin_for_calc), name, payload)
        st.success("已保存到应用 SQLite 历史记录。注意：Streamlit Cloud 重启/迁移时本地文件不保证永久保存，正式商用需外接托管数据库。")

with tabs[2]:
    st.subheader("竞品数据导入与自动汇总")
    st.write("上传你有权使用的 CSV 数据。建议列名：ASIN、产品名称、价格USD、评分、评论数、月销量估算、核心卖点。")
    st.download_button("下载 CSV 模板",
        pd.DataFrame([{"ASIN":"B000000001","产品名称":"示例产品A","价格USD":29.99,"评分":4.5,"评论数":320,"月销量估算":250,"核心卖点":"示例卖点"}]).to_csv(index=False).encode("utf-8-sig"),
        "competitor_template.csv","text/csv")
    uploaded = st.file_uploader("上传竞品 CSV", type=["csv"])
    if uploaded:
        try:
            df = pd.read_csv(uploaded)
            st.dataframe(df, use_container_width=True)
            numeric = [x for x in ["价格USD","评分","评论数","月销量估算"] if x in df.columns]
            if numeric:
                st.markdown("**竞品概览**")
                metrics = st.columns(len(numeric))
                for col, field in zip(metrics, numeric):
                    series = pd.to_numeric(df[field], errors="coerce").dropna()
                    col.metric(f"{field} 平均值", f"{series.mean():,.2f}" if len(series) else "无有效数据")
            if "价格USD" in df.columns:
                prices = pd.to_numeric(df["价格USD"], errors="coerce").dropna()
                if len(prices):
                    st.write(f"价格区间：{money(prices.min())} – {money(prices.max())}")
            if "ASIN" in df.columns:
                st.write(f"有效 ASIN 格式数量：{df['ASIN'].astype(str).str.upper().str.match(r'^[A-Z0-9]{10}$').sum()}")
            st.download_button("下载导入数据", df.to_csv(index=False).encode("utf-8-sig"), "competitors_clean.csv","text/csv")
        except Exception as e:
            st.error(f"CSV 读取失败：{e}")

with tabs[3]:
    st.subheader("美国知识产权检索辅助")
    ip_product = st.text_input("产品名称 / 品牌词 / 关键结构词", key="ip_product")
    ip_terms = st.text_input("补充英文检索词（用逗号分隔）", placeholder="例如 yarn holder, wool dispenser")
    q = " ".join(x for x in [ip_product, ip_terms] if x).strip()
    if q:
        enc = quote(q)
        st.markdown("**官方检索入口（打开后请自行核对检索式与结果）**")
        st.link_button("USPTO 专利检索入口", "https://ppubs.uspto.gov/pubwebapp/")
        st.link_button("USPTO 商标检索入口", "https://tmsearch.uspto.gov/")
        st.link_button("Google Patents 关键词检索", f"https://patents.google.com/xhr/query?url=q%3D{enc}")
        st.link_button("Google 搜索相似商品外观 / 图片", f"https://www.google.com/search?tbm=isch&q={enc}")
    st.markdown("**证据记录**")
    p_hits = st.text_area("专利线索（专利号、标题、权利人、状态、链接）", height=90)
    t_hits = st.text_area("商标线索（文字、注册号、类别、状态、权利人）", height=80)
    c_notes = st.text_area("版权 / 图片 / 包装 / 说明书素材来源", height=80)
    dress = st.text_area("Trade Dress：整体外观、包装、配色、装饰元素等观察", height=80)
    checks = {}
    for label in ["已检索产品名称及品牌词商标","已查看相似外观设计专利附图","已阅读相关实用专利权利要求","已核查专利状态、权利人及期限","已核查图片、包装、说明书素材授权"]:
        checks[label] = st.checkbox(label)
    if st.button("保存 IP 初筛证据记录"):
        save_record("", ip_product, {"type":"IP初筛","search_terms":q,"patent_hits":p_hits,"trademark_hits":t_hits,
                                     "copyright_notes":c_notes,"trade_dress":dress,"checks":checks})
        st.success("IP 初筛证据记录已保存。请勿把检索命中/未命中当作侵权或安全结论。")

with tabs[4]:
    st.subheader("历史分析记录")
    hist = records()
    if hist.empty:
        st.info("目前还没有保存记录。")
    else:
        view = hist.drop(columns=["payload"])
        st.dataframe(view, use_container_width=True)
        st.download_button("导出历史记录 CSV", view.to_csv(index=False).encode("utf-8-sig"), "analysis_history.csv","text/csv")
        selected = st.selectbox("查看记录详情", hist["id"].tolist())
        row = hist[hist["id"] == selected].iloc[0]
        st.json(json.loads(row["payload"]))

with tabs[5]:
    st.subheader("自动数据接入路线")
    st.markdown("""
**Amazon 商品目录数据**
- 正式自动接入优先走 Amazon Selling Partner API（SP-API）Catalog Items API。
- 需要 Seller Central / Developer Central 开发者配置、所需 API 角色与授权流程；仅输入 ASIN 不会自动授予数据访问权。
- Amazon SP-API 返回的数据字段受接口、角色、市场站点和授权范围限制。销量、竞争对手销量等指标不应假设能由目录 API 直接取得。
- 不要把 Amazon 密钥、LWA refresh token 写入 GitHub 代码。应放入 Streamlit Secrets，并按最小权限配置。

**美国知识产权数据**
- USPTO Patent Public Search、Trademark Search 可作为官方人工检索入口。
- USPTO Open Data Portal API 需要 USPTO.gov 账户及 API key；获得 key 后才能进一步开发自动查询。商标 TSDR API 也有独立 API key 要求。
- 自动检索不能替代专利权利要求比对、专利状态审查、商标近似分析及律师法律意见。

**部署与数据保存**
- 当前 SQLite 文件适合原型演示；云平台本地磁盘不应视为永久数据库。下一阶段建议使用托管 PostgreSQL。
""")
    st.markdown("官方资料：")
    st.markdown("- [Amazon SP-API 开发者入口](https://sell.amazon.com/developers)")
    st.markdown("- [Amazon SP-API Catalog Items](https://developer-docs.amazon.com/sp-api/reference/searchcatalogitems)")
    st.markdown("- [USPTO Open Data Portal](https://data.uspto.gov/)")
    st.markdown("- [USPTO Trademark Search](https://tmsearch.uspto.gov/)")
