# 数据库设计说明与数据字典

**学校：** 华东师范大学  
**姓名：** 胡雯馨  
**学号：** 10245501465  
**课程：** 当代数据管理系统  
**作业：** 大作业二：豆瓣系统开发  
**日期：** 2026年12月25日

## 1. 设计原则

数据库采用 PostgreSQL，围绕电影资料、用户行为和社区关系建模。实体表使用 BIGSERIAL 主键；关联表通过外键连接实体；对业务上不允许重复的关系设置 UNIQUE；对评分、观影状态和年份设置 CHECK；删除父记录时根据业务关系使用 `ON DELETE CASCADE`。

## 2. 实体与关系

- 用户与评分：一名用户可对多部电影评分；每个用户—电影组合最多一条评分。
- 用户与短评：一名用户可发布多条短评；每个用户—电影组合最多一条短评。
- 用户与观影状态：每个用户—电影组合最多一条状态。
- 电影与标签：多对多关系，通过 `movie_tags` 实现。
- 用户与收藏清单：一名用户可创建多个清单；清单与电影为多对多关系，通过 `collection_items` 实现。
- 用户与短评点赞：通过 `review_likes` 实现用户对短评的多对多点赞关系。
- 用户关注：`follows` 通过 `follower_id` 和 `following_id` 实现用户自关联多对多关系，并禁止关注自己。

## 3. 数据字典

### users — 用户表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| username | VARCHAR(50) | 非空、唯一 |
| password_hash | TEXT | 非空；存储密码哈希，导入历史账号使用不可登录标记 `!` |
| nickname | VARCHAR(100) | 非空 |
| created_at | TIMESTAMPTZ | 默认当前时间 |

### movies — 电影表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| source_id | VARCHAR(50) | 来源记录标识，唯一，可空 |
| source_url | TEXT | 来源页面链接 |
| title | VARCHAR(255) | 非空 |
| release_year | INTEGER | 年份范围 1888–2100，可空 |
| director | VARCHAR(255) | 导演，可空 |
| summary | TEXT | 简介，可空 |
| source_rating | NUMERIC(3,1) | 来源评分 0–10，可空 |
| source_rating_count | INTEGER | 来源评分人数，默认 0，非负 |
| created_at | TIMESTAMPTZ | 默认当前时间 |

### tags — 标签表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| name | VARCHAR(50) | 非空、唯一 |

### movie_tags — 电影标签关联表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| movie_id | BIGINT | 外键引用 movies，级联删除 |
| tag_id | BIGINT | 外键引用 tags，级联删除 |
| 主键 | (movie_id, tag_id) | 复合主键，防止重复关联 |

### ratings — 评分表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| user_id | BIGINT | 外键引用 users，级联删除 |
| movie_id | BIGINT | 外键引用 movies，级联删除 |
| rating | SMALLINT | 1–5 星 CHECK |
| created_at | TIMESTAMPTZ | 创建时间 |
| updated_at | TIMESTAMPTZ | 更新时间 |
| 唯一约束 | (user_id, movie_id) | 每位用户每部电影一条评分 |

### reviews — 短评表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| user_id | BIGINT | 外键引用 users，级联删除 |
| movie_id | BIGINT | 外键引用 movies，级联删除 |
| content | TEXT | 非空，且去除首尾空格后长度大于 0 |
| source_url | TEXT | 来源链接，可空 |
| created_at | TIMESTAMPTZ | 创建时间 |
| updated_at | TIMESTAMPTZ | 更新时间 |
| 唯一约束 | (user_id, movie_id) | 每位用户每部电影一条短评 |

### watch_status — 观影状态表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| user_id | BIGINT | 外键引用 users，级联删除 |
| movie_id | BIGINT | 外键引用 movies，级联删除 |
| status | VARCHAR(20) | 仅允许 want_to_watch、watching、watched |
| updated_at | TIMESTAMPTZ | 更新时间 |
| 唯一约束 | (user_id, movie_id) | 每位用户每部电影一条状态 |

### collections — 收藏清单表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| user_id | BIGINT | 外键引用 users，级联删除 |
| name | VARCHAR(100) | 非空 |
| description | TEXT | 清单说明，可空 |
| created_at | TIMESTAMPTZ | 创建时间 |
| 唯一约束 | (user_id, name) | 同一用户清单名唯一 |

### collection_items — 清单电影关联表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| collection_id | BIGINT | 外键引用 collections，级联删除 |
| movie_id | BIGINT | 外键引用 movies，级联删除 |
| recommendation | TEXT | 收藏备注/推荐理由，可空 |
| added_at | TIMESTAMPTZ | 添加时间 |
| 唯一约束 | (collection_id, movie_id) | 同一清单不重复收录同一电影 |

### review_likes — 短评点赞表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| user_id | BIGINT | 外键引用 users，级联删除 |
| review_id | BIGINT | 外键引用 reviews，级联删除 |
| created_at | TIMESTAMPTZ | 点赞时间 |
| 唯一约束 | (user_id, review_id) | 同一用户不能重复点赞同一短评 |

### follows — 用户关注表

| 字段 | 类型 | 约束/说明 |
|---|---|---|
| id | BIGSERIAL | 主键 |
| follower_id | BIGINT | 外键引用 users，级联删除，发起关注者 |
| following_id | BIGINT | 外键引用 users，级联删除，被关注者 |
| created_at | TIMESTAMPTZ | 关注时间 |
| 唯一约束 | (follower_id, following_id) | 防止重复关注 |
| CHECK | follower_id <> following_id | 禁止关注自己 |

## 4. 视图

### movie_rating_stats

按电影聚合站内评分，输出电影 ID、标题、平均分、评分数以及 1–5 星分布。使用 LEFT JOIN，确保尚无评分的电影仍可出现在统计中；平均分为空时以 0 展示。

### review_like_stats

按短评聚合点赞数，使用 LEFT JOIN 保留没有点赞的短评。

## 5. 索引与约束

`schema.sql` 显式创建的辅助索引包括：

- `idx_movies_title`：电影标题 GIN trigram 索引，支持模糊文本检索。
- `idx_movies_year`：按上映年份查询。
- `idx_movie_tags_tag`：按标签反查电影。
- `idx_ratings_movie`、`idx_reviews_movie`：按电影查询评分和短评。
- `idx_reviews_user_time`、`idx_ratings_user_time`：按用户及更新时间查询。
- `idx_watch_movie`：按电影查询观影状态。
- `idx_collection_items_movie`：按电影反查收藏项。
- `idx_follow_following`：按被关注用户查询关注者。
- `idx_likes_review`：按短评统计点赞。

此外，主键、唯一约束也会由 PostgreSQL 创建相应索引。运行证据 `database_indexes.txt` 中记录了当时数据库的 32 个索引；该总数包含主键和唯一约束索引，不等于 schema.sql 中显式声明的辅助索引数量。

## 6. ER 图

见 `erd.md`。数据库建表的最终依据是 `database/schema.sql`。
