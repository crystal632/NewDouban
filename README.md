**GitHub 代码仓库：** https://github.com/crystal632/NewDouban

# NewDouban：基于 PostgreSQL 的电影评分与兴趣社区

**学校：** 华东师范大学  
**姓名：** 胡雯馨  
**学号：** 10245501465  
**课程：** 当代数据管理系统  
**作业：** 大作业二：豆瓣系统开发  
**日期：** 2026年12月25日

## 1. 项目简介

NewDouban 是一个使用 Flask 与 PostgreSQL 实现的电影评分和兴趣社区课程设计。系统包含电影浏览与搜索、标签筛选、电影详情、用户注册登录、评分、短评、观影状态、收藏清单、短评点赞、用户关注、关注动态、排行榜、数据洞察及基于电影标签的可解释推荐。

当前演示数据规模：4 部电影、7 个标签、20 条导入短评、20 条导入评分。测试证据记录了 23 项自动化测试全部通过。该数据规模适合课程功能演示，不代表大规模生产环境性能。

## 2. 技术栈

- Python 3.14（开发环境）
- Flask 3.1
- PostgreSQL 18（开发环境）
- Psycopg 3
- Jinja2、HTML、CSS、JavaScript
- pytest
- BeautifulSoup、Requests（数据采集与解析）

## 3. 目录结构

```text
NewDouban/
├── app.py                    # Flask 应用入口及核心路由
├── analytics.py              # 数据洞察、个性化推荐
├── community.py              # 收藏、关注、动态、点赞等社区功能
├── db.py                     # PostgreSQL 连接
├── database/
│   ├── schema.sql            # 表、约束、索引、视图
│   └── performance.sql       # SQL 执行计划与性能检查
├── crawler/                  # 采集、清洗、导入脚本
├── data/                     # 清洗后数据及原始页面
├── static/                   # CSS、JavaScript、电影海报
├── templates/                # Jinja2 页面模板
├── tests/                    # 自动化测试
├── evidence/                 # 测试、导入、SQL 实验记录
└── docs/                     # 项目文档
```

## 4. 环境配置

以下命令以 WSL Ubuntu 为例。先安装系统依赖：

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip postgresql postgresql-contrib
sudo service postgresql start
```

创建数据库与账号（如已有同名账号/数据库，请勿重复执行 CREATE）：

```bash
sudo -u postgres psql
```

在 psql 中执行：

```sql
CREATE ROLE newdouban WITH LOGIN PASSWORD '请替换为自己的强密码';
CREATE DATABASE newdouban OWNER newdouban ENCODING 'UTF8';
\q
```

建立虚拟环境并安装依赖：

```bash
cd ~/NewDouban
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

创建本地 `.env` 文件。不要将 `.env` 上传到公开仓库：

```bash
cat > .env <<'ENV'
DATABASE_URL=postgresql://newdouban:请替换为自己的强密码@localhost:5432/newdouban
FLASK_SECRET_KEY=请替换为随机长字符串
ENV
```

可用下面命令生成 Flask 密钥，再手动填入 `.env`：

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 5. 初始化数据库与导入数据

```bash
sudo service postgresql start
cd ~/NewDouban
source .venv/bin/activate
psql -h localhost -U newdouban -d newdouban -f database/schema.sql
python -m crawler.import_data
```

`schema.sql` 会创建业务表、约束、索引和统计视图；导入脚本读取 `data/movies_clean.json`，并按来源 ID、标签及短评进行导入。请只对自己有权使用的数据执行导入和展示。

## 6. 启动系统

```bash
cd ~/NewDouban
source .venv/bin/activate
python app.py
```

浏览器访问：<http://localhost:5000>

默认没有可登录的演示管理员账号。请通过网站注册一个新用户后体验评分、短评、收藏、关注等需要登录的功能。导入的历史短评账号被设置为不可登录账号。

## 7. 运行测试

确保 PostgreSQL 服务、数据库、`.env` 和数据已准备好：

```bash
python -m pytest -v tests/ 2>&1 | tee evidence/final_tests.txt
```

项目随附的 `evidence/final_tests.txt` 记录：23 项测试通过，耗时 2.82 秒。重新运行测试后，应以本机最新输出为准。

## 8. SQL 性能实验

```bash
psql -h localhost -U newdouban -d newdouban \
  -P pager=off -f database/performance.sql \
  | tee evidence/sql_performance.txt
```

实验覆盖关键词搜索、多表标签筛选、评分排行榜、索引使用统计和表空间占用。当前只有少量演示数据，执行计划和时间仅用于课程演示，不能外推到生产规模。

## 9. 安全与使用说明

- 密码使用 Werkzeug 安全哈希保存。
- 数据库访问使用 Psycopg 参数化查询。
- POST 请求使用 Session CSRF Token 校验。
- 登录态 Cookie 设置 HttpOnly 与 SameSite=Lax。
- 导入的历史账号不可登录。
- 课程演示环境使用 Flask 开发服务器，不应用于公网生产部署。
- `.env`、真实密码、个人数据不得提交到公开代码仓库。
- 电影海报、来源页面及短评内容的公开展示应遵守来源网站条款、版权和合理使用要求。

## 10. 文档索引

- `docs/project_report.md`：项目设计与实现报告
- `docs/database_design.md`：数据库设计与数据字典
- `docs/erd.md`：ER 图（Mermaid）
- `docs/test_report.md`：测试报告
- `docs/sql_performance_report.md`：SQL 性能实验分析
- `docs/ai_usage_record.md`：AI 辅助开发记录

