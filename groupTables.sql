-- Query 1:
-- SELECT
-- 	f.movie_name,
-- 	f.budget,
-- 	f.worldwide_gross,
-- 	(f.worldwide_gross - f.budget) AS profit
-- FROM FINANCES F
-- WHERE f.budget IS NOT NULL AND f.worldwide_gross IS NOT NULL AND EXISTS(
-- 	SELECT 1
-- 	FROM BOOKS B
-- 	WHERE f.movie_name = b.title
-- 	OR f.movie_name LIKE b.title || ': Part %'
-- 	OR f.movie_name LIKE b.title || ': %'
-- )
-- ORDER BY profit DESC
-- LIMIT 20;

-- Query 2:
SELECT 
	CASE
		WHEN b.publication_year BETWEEN 1900 AND 1949 THEN '1900-1949'
		WHEN b.publication_year BETWEEN 1950 AND 1999 THEN '1950-1999'
	END AS time_period,
	COUNT(f.movie_id) AS total_movies,
	ROUND(AVG(f.worldwide_gross - f.budget), 2) AS avg_profit,
	SUM (f.worldwide_gross - f.budget) AS total_profit
FROM books b
JOIN finances f
	ON f.movie_name = b.title
	OR f.movie_name LIKE b.title || ': Part %'
	OR f.movie_name LIKE b.title || ': %'
WHERE (b.publication_year BETWEEN 1900 AND 1949 
		OR b.publication_year BETWEEN 1950 AND 1999)
	AND f.budget IS NOT NULL AND f.worldwide_gross IS NOT NULL
GROUP BY time_period
ORDER BY time_period;

-- views:
-- DROP VIEW IF EXISTS top_20_adaptations;
-- DROP VIEW IF EXISTS adaptation_profitability;
-- DROP VIEW IF EXISTS book_movie_matches;


-- -- view 1-
-- CREATE OR REPLACE VIEW book_movie_matches AS
-- SELECT
--     f.movie_id,
--     f.movie_name,
--     f.budget,
--     f.worldwide_gross
-- FROM finances f
-- WHERE EXISTS (
--     SELECT 1
--     FROM books b
--     WHERE LOWER(TRIM(f.movie_name)) = LOWER(TRIM(b.title))
--        OR LOWER(TRIM(f.movie_name))
--           LIKE LOWER(TRIM(b.title)) || ': Part %'
--        OR LOWER(TRIM(f.movie_name))
--           LIKE LOWER(TRIM(b.title)) || ': %'
-- );
-- -- view 2-
-- CREATE OR REPLACE VIEW adaptation_profitability AS
-- SELECT
--     movie_id,
--     movie_name,
--     budget,
--     worldwide_gross,
--     (worldwide_gross - budget) AS profit
-- FROM book_movie_matches
-- WHERE budget IS NOT NULL AND worldwide_gross IS NOT NULL;
-- -- view 3-
-- CREATE OR REPLACE VIEW top_20_adaptations AS
-- SELECT
--     movie_name,
--     budget,
--     worldwide_gross,
--     profit
-- FROM adaptation_profitability
-- ORDER BY profit DESC
-- LIMIT 20;

-- SELECT *
-- FROM top_20_adaptations
-- ORDER BY profit DESC;
		
