# NewDouban 数据库 ER 图

**学校：** 华东师范大学  
**姓名：** 胡雯馨  
**学号：** 10245501465  
**课程：** 当代数据管理系统  
**作业：** 大作业二：豆瓣系统开发  
**日期：** 2026年12月25日

以下 Mermaid ER 图可在支持 Mermaid 的 Markdown 编辑器或文档工具中渲染。

```mermaid
erDiagram
    USERS ||--o{ RATINGS : gives
    MOVIES ||--o{ RATINGS : receives
    USERS ||--o{ REVIEWS : writes
    MOVIES ||--o{ REVIEWS : has
    USERS ||--o{ WATCH_STATUS : tracks
    MOVIES ||--o{ WATCH_STATUS : tracked_as
    MOVIES ||--o{ MOVIE_TAGS : classified_by
    TAGS ||--o{ MOVIE_TAGS : labels
    USERS ||--o{ COLLECTIONS : owns
    COLLECTIONS ||--o{ COLLECTION_ITEMS : contains
    MOVIES ||--o{ COLLECTION_ITEMS : saved_in
    USERS ||--o{ REVIEW_LIKES : likes
    REVIEWS ||--o{ REVIEW_LIKES : receives
    USERS ||--o{ FOLLOWS : follower
    USERS ||--o{ FOLLOWS : followed

    USERS {
        bigint id PK
        varchar username UK
        text password_hash
        varchar nickname
        timestamptz created_at
    }
    MOVIES {
        bigint id PK
        varchar source_id UK
        varchar title
        integer release_year
        varchar director
        numeric source_rating
        integer source_rating_count
    }
    TAGS {
        bigint id PK
        varchar name UK
    }
    MOVIE_TAGS {
        bigint movie_id PK,FK
        bigint tag_id PK,FK
    }
    RATINGS {
        bigint id PK
        bigint user_id FK
        bigint movie_id FK
        smallint rating
        timestamptz created_at
        timestamptz updated_at
    }
    REVIEWS {
        bigint id PK
        bigint user_id FK
        bigint movie_id FK
        text content
        text source_url
        timestamptz created_at
        timestamptz updated_at
    }
    WATCH_STATUS {
        bigint id PK
        bigint user_id FK
        bigint movie_id FK
        varchar status
        timestamptz updated_at
    }
    COLLECTIONS {
        bigint id PK
        bigint user_id FK
        varchar name
        text description
        timestamptz created_at
    }
    COLLECTION_ITEMS {
        bigint id PK
        bigint collection_id FK
        bigint movie_id FK
        text recommendation
        timestamptz added_at
    }
    REVIEW_LIKES {
        bigint id PK
        bigint user_id FK
        bigint review_id FK
        timestamptz created_at
    }
    FOLLOWS {
        bigint id PK
        bigint follower_id FK
        bigint following_id FK
        timestamptz created_at
    }
```

**说明：** `movie_rating_stats` 和 `review_like_stats` 是统计视图，不是基础实体表，因此没有作为实体加入 ER 图。`movie_tags`、`collection_items`、`review_likes` 和 `follows` 用于实现多对多或自关联关系。
