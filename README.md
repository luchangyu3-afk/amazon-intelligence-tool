# Amazon 产品情报工作台（MVP）

这是一个供初学者启动的 Streamlit 原型，包含：
1. 产品机会与利润估算
2. 竞品 CSV 上传和模板
3. 美国知识产权风险初筛记录

## 本地运行（Mac）
1. 安装 Python 3.11 或更新版本。
2. 解压项目文件夹，在终端进入该文件夹。
3. 创建虚拟环境：
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
4. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
5. 启动：
   ```bash
   streamlit run app.py
   ```
6. 浏览器打开终端显示的本地地址（通常是 http://localhost:8501）。

## 云端部署（Streamlit Community Cloud）
1. 创建 GitHub 账号并新建一个 Private repository（私有仓库）。
2. 上传 `app.py` 和 `requirements.txt`（也可上传 README）。
3. 登录 Streamlit Community Cloud，连接 GitHub。
4. 选择仓库、分支和主文件 `app.py`，点击 Deploy。
5. 部署后用浏览器访问应用地址。

注意：部署平台的免费层、休眠策略、私有仓库支持和资源限制可能变化，以平台当前说明为准。不要把 API 密钥写进代码或提交到 GitHub；后续应使用平台的 Secrets 功能。

## 重要限制
- 当前不连接 Amazon，不会自动获取销量、BSR、评论或价格。
- 选品分数是演示算法，不能当作真实市场数据。
- 当前知识产权模块只是证据记录和人工初筛清单，不提供法律结论。
- 正式商用前需接入合规授权的数据源、云数据库、用户认证、访问控制、备份和安全审查。
