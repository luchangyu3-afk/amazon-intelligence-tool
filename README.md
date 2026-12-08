# Amazon 产品情报工作台 V2

## V2 新增
- ASIN 格式校验、Amazon 商品页快捷入口与分析档案入口
- 选品利润模型：贡献利润、利润率、盈亏平衡售价、目标利润率提示
- 竞品 CSV 导入、汇总统计、模板下载
- 美国 IP 初筛官方检索入口、检索证据与检查清单留档
- SQLite 历史记录与 CSV 导出

## 部署到现有 Streamlit Cloud 应用
1. 解压本 ZIP。
2. 在 GitHub 仓库 `amazon-intelligence-tool` 点击 Add file -> Upload files。
3. 上传并覆盖仓库根目录中的 `app.py`、`requirements.txt`、`README.md`。
4. Commit changes。
5. Streamlit Community Cloud 通常会检测到 GitHub 更新并自动重新部署；若没有，请在应用菜单选择 Reboot app。

## 自动数据接入说明
此版本没有伪造自动 Amazon 数据。真正的商品目录自动查询需 Amazon SP-API 开发者配置、角色和授权。销量/竞品销量并不保证由 Catalog API 提供。USPTO ODP API 需要 USPTO.gov 账户和 API key。请先完成对应官方授权，再把密钥放入 Streamlit Secrets，不能写进代码或公开仓库。

## 运行
`pip install -r requirements.txt`
`streamlit run app.py`

## 限制
- ASIN 不是销量数据；当前没有自动读取实时 Amazon 价格、销量、BSR 或评论。
- IP 功能是官方检索入口和证据留档，不是自动侵权判定。
- SQLite 本地文件在云端重启/迁移时不保证永久保存；商用版本需托管数据库、用户认证、备份与安全审查。
