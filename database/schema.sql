BEGIN;

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nickname VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS movies (
    id BIGSERIAL PRIMARY KEY,
    source_id VARCHAR(50) UNIQUE,
    source_url TEXT,
    title VARCHAR(255) NOT NULL,
    release_year INTEGER CHECK (release_year BETWEEN 1888 AND 2100),
    director VARCHAR(255),
    summary TEXT,
    source_rating NUMERIC(3,1)
        CHECK (source_rating BETWEEN 0 AND 10),
    source_rating_count INTEGER NOT NULL DEFAULT 0
        CHECK (source_rating_count >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tags (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS movie_tags (
    movie_id BIGINT NOT NULL REFERENCES movies(id)
        ON DELETE CASCADE,
    tag_id BIGINT NOT NULL REFERENCES tags(id)
        ON DELETE CASCADE,
    PRIMARY KEY (movie_id, tag_id)
);

CREATE TABLE IF NOT EXISTS ratings (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    movie_id BIGINT NOT NULL REFERENCES movies(id)
        ON DELETE CASCADE,
    rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, movie_id)
);

CREATE TABLE IF NOT EXISTS reviews (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    movie_id BIGINT NOT NULL REFERENCES movies(id)
        ON DELETE CASCADE,
    content TEXT NOT NULL CHECK (LENGTH(TRIM(content)) > 0),
    source_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, movie_id)
);

CREATE TABLE IF NOT EXISTS watch_status (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    movie_id BIGINT NOT NULL REFERENCES movies(id)
        ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL CHECK (
        status IN ('want_to_watch', 'watching', 'watched')
    ),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, movie_id)
);

CREATE TABLE IF NOT EXISTS collections (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, name)
);

CREATE TABLE IF NOT EXISTS collection_items (
    id BIGSERIAL PRIMARY KEY,
    collection_id BIGINT NOT NULL REFERENCES collections(id)
        ON DELETE CASCADE,
    movie_id BIGINT NOT NULL REFERENCES movies(id)
        ON DELETE CASCADE,
    recommendation TEXT,
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (collection_id, movie_id)
);

CREATE TABLE IF NOT EXISTS review_likes (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    review_id BIGINT NOT NULL REFERENCES reviews(id)
        ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, review_id)
);

CREATE TABLE IF NOT EXISTS follows (
    id BIGSERIAL PRIMARY KEY,
    follower_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    following_id BIGINT NOT NULL REFERENCES users(id)
        ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (follower_id, following_id),
    CHECK (follower_id <> following_id)
);

-- 查询索引

CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE INDEX IF NOT EXISTS idx_movies_title
    ON movies USING GIN (title gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_movies_year
    ON movies(release_year);

CREATE INDEX IF NOT EXISTS idx_movie_tags_tag
    ON movie_tags(tag_id);

CREATE INDEX IF NOT EXISTS idx_ratings_movie
    ON ratings(movie_id);

CREATE INDEX IF NOT EXISTS idx_reviews_movie
    ON reviews(movie_id);

CREATE INDEX IF NOT EXISTS idx_reviews_user_time
    ON reviews(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_ratings_user_time
    ON ratings(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_watch_movie
    ON watch_status(movie_id);

CREATE INDEX IF NOT EXISTS idx_collection_items_movie
    ON collection_items(movie_id);

CREATE INDEX IF NOT EXISTS idx_follow_following
    ON follows(following_id);

CREATE INDEX IF NOT EXISTS idx_likes_review
    ON review_likes(review_id);

-- 实时评分统计视图

CREATE OR REPLACE VIEW movie_rating_stats AS
SELECT
    m.id AS movie_id,
    m.title,
    COALESCE(ROUND(AVG(r.rating), 2), 0) AS average_rating,
    COUNT(r.id) AS rating_count,
    COUNT(r.id) FILTER (WHERE r.rating = 1) AS stars_1,
    COUNT(r.id) FILTER (WHERE r.rating = 2) AS stars_2,
    COUNT(r.id) FILTER (WHERE r.rating = 3) AS stars_3,
    COUNT(r.id) FILTER (WHERE r.rating = 4) AS stars_4,
    COUNT(r.id) FILTER (WHERE r.rating = 5) AS stars_5
FROM movies m
LEFT JOIN ratings r ON m.id = r.movie_id
GROUP BY m.id, m.title;

-- 短评点赞统计视图

CREATE OR REPLACE VIEW review_like_stats AS
SELECT
    r.id AS review_id,
    COUNT(l.id) AS like_count
FROM reviews r
LEFT JOIN review_likes l ON r.id = l.review_id
GROUP BY r.id;

COMMIT;
