# Amazon 美国站自动选品工作台 V3

这是一个以“先设定条件，再自动发现和筛选商品”为核心的 Streamlit 应用。

## 功能
- Keepa Product Finder 按关键词、价格、BSR、评论数发现候选 ASIN。
- 批量获取商品标题、品牌、当前价格、BSR、评论数、评分等数据。
- 按用户设置的硬性条件筛选；关键字段缺失时不进入合格名单。
- 按成本假设计算预估贡献利润率。
- 保存历史筛选条件和结果，支持 CSV 导出。

## 启动
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 配置 Keepa API Key
在 Streamlit Cloud → App → Settings → Secrets 中添加：
```toml
KEEPA_API_KEY = "你的 Keepa API Key"
```
也可以在应用的自动选品页面临时输入。不要把真实 API Key 提交到 GitHub。

## 关键边界
- 真实自动发现需要有效 Keepa API 订阅和 Token；没有 Key 时不提供虚构数据。
- 当前搜索由关键词驱动，后续可扩展类目节点映射和自动分页。
- BSR 不等于销量，应用不会伪造月销量。
- 利润率依赖用户填写的成本假设。
- 本应用不是法律意见；IP 风险检索需要独立开发并人工核验。
