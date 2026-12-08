import streamlit as st
import pandas as pd
import sqlite3, json, re, os, time
from datetime import datetime, timezone
from pathlib import Path

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "amazon_intelligence.db"

st.set_page_config(page_title="Amazon 自动选品工作台", page_icon="📦", layout="wide")

# -------------------- storage --------------------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS scans (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        criteria TEXT NOT NULL, results TEXT NOT NULL, source TEXT NOT NULL
    )""")
    return conn

def save_scan(criteria, results, source):
    conn = db()
    conn.execute("INSERT INTO scans(created_at,criteria,results,source) VALUES(?,?,?,?)",
                 (datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  json.dumps(criteria, ensure_ascii=False),
                  results.to_json(orient="records", force_ascii=False), source))
    conn.commit(); conn.close()

def load_scans():
    conn = db(); df = pd.read_sql_query("SELECT * FROM scans ORDER BY id DESC", conn); conn.close()
    return df

def money(v):
    return "—" if pd.isna(v) else f"${float(v):,.2f}"

def get_keepa_key():
    try:
        return st.secrets.get("KEEPA_API_KEY", "")
    except Exception:
        return os.getenv("KEEPA_API_KEY", "")

def keepa_scan(key, keywords, min_price, max_price, max_rank, max_reviews, result_limit, category_ids):
    """Discover ASINs with Keepa Product Finder, then fetch product records.
    All returned measurements remain source-labelled; no sales are fabricated.
    """
    try:
        import keepa
    except ImportError as exc:
        raise RuntimeError("缺少 keepa 依赖。请确认 requirements.txt 已安装 keepa。") from exc

    api = keepa.Keepa(key, timeout=120)
    found = []
    per_keyword = max(20, min(100, result_limit // max(1, len(keywords))))
    for word in keywords:
        params = {
            "title": word,
            "current_NEW_gte": int(min_price * 100),
            "current_NEW_lte": int(max_price * 100),
            "current_SALES_lte": int(max_rank),
            "current_COUNT_REVIEWS_lte": int(max_reviews),
            "sort": [["current_SALES", "asc"]],
            "perPage": per_keyword,
            "page": 0,
        }
        if category_ids:
            params["categories_include"] = category_ids
        try:
            asins = api.product_finder(params, domain="US", wait=True, n_products=per_keyword)
            found.extend(asins or [])
        except Exception as e:
            st.warning(f"关键词“{word}”搜索失败：{e}")
    # preserve order, deduplicate and cap detail requests
    asins = list(dict.fromkeys(found))[:result_limit]
    if not asins:
        return pd.DataFrame(), 0
    products = api.query(asins, domain="US", history=False, stats=90)
    rows = []
    for p in products or []:
        stats = p.get("stats") or {}
        current = stats.get("current") or {}
        title = p.get("title") or ""
        asin = p.get("asin") or ""
        # Keepa prices and rank are current snapshots. Prices are cents; rank is ordinal.
        price_cents = current.get("NEW")
        if price_cents is None or price_cents < 0:
            price_cents = p.get("csv", [])[1] if len(p.get("csv", [])) > 1 else None
        price = (price_cents / 100) if isinstance(price_cents, (int, float)) and price_cents >= 0 else None
        rank = current.get("SALES")
        reviews = current.get("COUNT_REVIEWS")
        rating_raw = current.get("RATING")
        rating = (rating_raw / 10) if isinstance(rating_raw, (int, float)) and rating_raw >= 0 else None
        brand = p.get("brand") or ""
        category = p.get("categoryTree") or []
        category_name = " / ".join([x.get("name", "") for x in category if isinstance(x, dict)])
        monthly_sold = p.get("monthlySold")
        rows.append({
            "ASIN": asin, "产品名称": title, "品牌": brand, "类目": category_name,
            "当前价格USD": price, "当前BSR": rank, "评论数": reviews,
            "评分": rating, "月销量数据": monthly_sold,
            "商品链接": f"https://www.amazon.com/dp/{asin}",
            "数据来源": "Keepa API", "抓取时间UTC": datetime.now(timezone.utc).isoformat(timespec="seconds")
        })
    return pd.DataFrame(rows), len(asins)

# -------------------- UI --------------------
st.title("📦 Amazon 美国站自动选品工作台")
st.caption("V3｜条件驱动的商品发现、严格筛选与候选品排序")
st.warning("真实自动选品需要 Keepa API Key 或其他获授权的数据接口。本系统不会绕过 Amazon 限制；没有 API Key 时不会伪造商品、销量或市场数据。选品结果是研究线索，不构成投资或法律意见。")

tabs = st.tabs(["自动选品", "候选产品库", "筛选记录", "数据接入与说明"])

with tabs[0]:
    st.subheader("设置你的选品条件")
    st.write("系统会在选定类目关键词中自动发现 ASIN，再按你设定的硬性条件过滤。未达到条件的商品不会进入合格名单。")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**搜索范围**")
        categories = st.multiselect("目标类目（用于记录本次搜索范围）", ["家居 Home & Kitchen", "厨房 Kitchen & Dining", "宠物 Pet Supplies", "手工 Arts, Crafts & Sewing", "户外 Patio, Lawn & Garden / Sports & Outdoors"], default=["家居 Home & Kitchen", "厨房 Kitchen & Dining", "宠物 Pet Supplies", "手工 Arts, Crafts & Sewing", "户外 Patio, Lawn & Garden / Sports & Outdoors"])
        category_ids_text = st.text_input("Keepa 类目节点 ID（可选，多个用逗号分隔）", help="填写后才会在数据源层面限定类目；留空时关键词搜索可能返回其他类目商品。可在 Keepa 类目搜索中查询节点 ID。")
        keyword_text = st.text_area("补充英文搜索词（每行一个；建议填写具体产品词）", "home organizer\nkitchen storage\npet accessories\ncraft supplies\noutdoor accessories", height=145)
        result_limit = st.slider("每次最多获取候选商品数", 20, 200, 100, 20)
    with c2:
        st.markdown("**硬性筛选条件**")
        min_price, max_price = st.slider("当前售价范围（USD）", 5, 200, (20, 60), 1)
        max_rank = st.number_input("最大 BSR（数字越小通常排名越靠前）", min_value=100, max_value=1000000, value=50000, step=1000)
        max_reviews = st.number_input("评论数上限（用于寻找竞争相对较低的产品）", min_value=0, max_value=100000, value=500, step=50)
        min_rating = st.slider("最低评分要求（结果后置过滤）", 0.0, 5.0, 4.0, 0.1)
        min_margin = st.slider("目标贡献利润率（估算）%", 0, 80, 25, 1)
        landed_cost = st.number_input("单件到岸成本 USD（用于利润筛选）", min_value=0.0, value=8.0, step=0.5)
        fba_fee = st.number_input("预估 FBA 配送费 USD", min_value=0.0, value=4.5, step=0.25)
        referral_pct = st.number_input("平台佣金比例 %", min_value=0.0, max_value=30.0, value=15.0, step=0.5)
        ads_pct = st.number_input("广告及其他可变成本比例 %", min_value=0.0, max_value=50.0, value=10.0, step=0.5)
    st.caption("注意：BSR、售价、评论数、评分是数据源当前可提供的指标；月销量并非所有商品都有可靠字段。利润率按你填写的成本假设计算，不包含税务、退货等未填写成本。")

    api_key_input = st.text_input("Keepa API Key（也可配置到 Streamlit Secrets）", value="", type="password", help="API Key 不要写进 GitHub 代码或发给任何人。可在 Keepa 账户的 API 页面获取。")
    effective_key = api_key_input.strip() or get_keepa_key()
    keywords = [x.strip() for x in keyword_text.splitlines() if x.strip()]
    if st.button("🚀 开始自动搜索并严格筛选", type="primary", use_container_width=True):
        if not effective_key:
            st.error("尚未配置 Keepa API Key。请先申请 Keepa API 服务并把 Key 填在上方，或配置到 Streamlit Secrets。")
        elif not keywords:
            st.error("请至少填写一个英文搜索词。")
        else:
            with st.spinner("正在通过 Keepa Product Finder 搜索商品并获取数据，请稍候……"):
                try:
                    category_ids = [x.strip() for x in category_ids_text.split(",") if x.strip().isdigit()]
                    raw, discovered = keepa_scan(effective_key, keywords, min_price, max_price, max_rank, max_reviews, result_limit, category_ids)
                    if raw.empty:
                        st.warning("数据源没有返回候选商品。可以扩大价格/BSR/评论数范围，或更换更具体的英文关键词。")
                    else:
                        raw["当前价格USD"] = pd.to_numeric(raw["当前价格USD"], errors="coerce")
                        raw["当前BSR"] = pd.to_numeric(raw["当前BSR"], errors="coerce")
                        raw["评论数"] = pd.to_numeric(raw["评论数"], errors="coerce")
                        raw["评分"] = pd.to_numeric(raw["评分"], errors="coerce")
                        raw["月销量数据"] = pd.to_numeric(raw["月销量数据"], errors="coerce")
                        raw["预估单件利润USD"] = raw["当前价格USD"] * (1 - (referral_pct + ads_pct)/100) - landed_cost - fba_fee
                        raw["预估贡献利润率%"] = raw["预估单件利润USD"] / raw["当前价格USD"] * 100
                        # Strict filter: missing key metrics do not pass.
                        passed = raw[
                            raw["当前价格USD"].between(min_price, max_price, inclusive="both") &
                            raw["当前BSR"].notna() & (raw["当前BSR"] <= max_rank) &
                            raw["评论数"].notna() & (raw["评论数"] <= max_reviews) &
                            raw["评分"].notna() & (raw["评分"] >= min_rating) &
                            raw["预估贡献利润率%"].notna() & (raw["预估贡献利润率%"] >= min_margin)
                        ].copy()
                        passed["筛选结论"] = "符合全部硬性条件"
                        failed = len(raw) - len(passed)
                        st.session_state["latest_candidates"] = passed
                        st.session_state["latest_raw_candidates"] = raw
                        criteria = {"market":"Amazon.com US", "categories":categories, "category_node_ids":category_ids, "keywords":keywords,
                                    "price_range":[min_price,max_price], "max_bsr":max_rank,
                                    "max_reviews":max_reviews, "min_rating":min_rating,
                                    "min_margin_pct":min_margin, "landed_cost":landed_cost,
                                    "fba_fee":fba_fee, "referral_pct":referral_pct, "ads_pct":ads_pct}
                        save_scan(criteria, passed, "Keepa API")
                        st.success(f"搜索完成：发现 {discovered} 个 ASIN；获取商品数据 {len(raw)} 条；严格符合条件 {len(passed)} 条；未通过 {failed} 条。")
                        if passed.empty:
                            st.info("本次没有商品满足全部条件。这是严格筛选的正常结果，不会为了凑数量而放宽条件。")
                        else:
                            st.dataframe(passed.sort_values("预估贡献利润率%", ascending=False), use_container_width=True, hide_index=True)
                            st.download_button("下载符合条件的产品 CSV", passed.to_csv(index=False).encode("utf-8-sig"), "qualified_products.csv", "text/csv")
                except Exception as e:
                    st.error(f"自动搜索失败：{e}")
                    st.info("请确认 Keepa API 订阅/Token 余额、Key、网络连接和 API 权限。")

with tabs[1]:
    st.subheader("候选产品库")
    st.caption("只展示最近一次搜索的真实数据。商品是否通过硬性条件会明确标注。")
    if "latest_raw_candidates" in st.session_state:
        raw = st.session_state["latest_raw_candidates"]
        passed = st.session_state.get("latest_candidates", pd.DataFrame())
        st.metric("最近一次搜索候选数", len(raw))
        st.metric("符合全部条件", len(passed))
        st.markdown("**全部候选商品（包含未通过者，便于查看淘汰原因）**")
        st.dataframe(raw, use_container_width=True, hide_index=True)
    else:
        st.info("还没有搜索结果。请先到“自动选品”设置条件并开始搜索。")

with tabs[2]:
    st.subheader("历史筛选记录")
    hist = load_scans()
    if hist.empty:
        st.info("暂时没有历史筛选记录。")
    else:
        hist["合格产品数"] = hist["results"].apply(lambda x: len(json.loads(x)) if x else 0)
        st.dataframe(hist[["id", "created_at", "source", "合格产品数"]], use_container_width=True, hide_index=True)
        choice = st.selectbox("查看某次筛选条件", hist["id"].tolist())
        rec = hist[hist["id"] == choice].iloc[0]
        st.json(json.loads(rec["criteria"]))
        old = pd.DataFrame(json.loads(rec["results"]))
        if not old.empty:
            st.dataframe(old, use_container_width=True, hide_index=True)
            st.download_button("导出这次筛选结果", old.to_csv(index=False).encode("utf-8-sig"), f"scan_{choice}.csv", "text/csv")

with tabs[3]:
    st.subheader("数据接入说明")
    st.markdown("""
### 当前版本的自动化能力
- 使用 Keepa Product Finder 按商品标题关键词、当前售价、BSR、评论数等条件自动发现 ASIN。
- 再批量查询商品详情，读取数据源实际返回的标题、品牌、价格、BSR、评论数、评分等字段。
- 根据你的硬性条件筛选；关键字段缺失的商品不会被判定为合格。
- 按成本假设计算贡献利润率。成本参数由你设定，结果是估算，不是实际结算利润。

### 开始使用前需要
1. 在 [Keepa API 页面](https://keepa.com/#!api) 购买/启用 API 访问并获取 API Key。
2. 把 Key 填在“自动选品”页，或在 Streamlit Cloud 的 App settings → Secrets 中设置：

```toml
KEEPA_API_KEY = "你的 Keepa API Key"
```

3. 搜索会消耗 Keepa API Token。Product Finder 的 Token 成本及限制以 Keepa 当前套餐说明为准。

### 重要限制
- 目前是关键词驱动的商品发现，不代表已经覆盖 Amazon 所有商品；要扩大覆盖面，需要持续完善类目节点、关键词库和分页策略。
- 选择类目标签用于记录搜索意图；只有填写 Keepa 类目节点 ID 后，才会在数据源层面严格限定类目。未填写节点 ID 时，关键词搜索可能跨类目，需查看返回的实际类目字段。
- BSR 不是销量。当前版本不把 BSR 换算成虚构月销量；若月销量字段缺失会留空。
- Keepa 数据可能有延迟或缺失；每条结果都标注数据来源和抓取时间。
- IP 风险筛查是独立模块，必须基于官方 USPTO 等数据库继续开发；当前版本不把商品自动标记为“无侵权风险”。
- 请遵守 Amazon、Keepa 的服务条款和数据授权范围。

### 官方资料
- [Keepa API 文档](https://keepa.com/api-docs/)
- [Keepa Product Finder 文档](https://keepaapi.readthedocs.io/en/latest/product_finder.html)
- [Keepa API 套餐与 Token 说明](https://keepa.com/api-docs/plans-tokens.html)
""")
