\echo ===== EXPERIMENT 1: Movie keyword search =====

EXPLAIN (ANALYZE, BUFFERS)
SELECT id,title,director
FROM movies
WHERE title ILIKE '%千与千寻%';

\echo ===== EXPERIMENT 2: Multi-table tag filtering =====

EXPLAIN (ANALYZE, BUFFERS)
SELECT m.id,m.title
FROM movies m
JOIN movie_tags mt ON mt.movie_id=m.id
JOIN tags t ON t.id=mt.tag_id
WHERE t.name='剧情';

\echo ===== EXPERIMENT 3: Rating ranking =====

EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM movie_rating_stats
ORDER BY average_rating DESC,rating_count DESC;

\echo ===== EXPERIMENT 4: Index usage statistics =====

SELECT
    relname AS table_name,
    indexrelname AS index_name,
    idx_scan AS scans
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC,indexrelname;

\echo ===== EXPERIMENT 5: Database storage =====

SELECT
    relname AS table_name,
    pg_size_pretty(
        pg_total_relation_size(relid)
    ) AS total_size
FROM pg_stat_user_tables
ORDER BY pg_total_relation_size(relid) DESC;
