-- Each item has 500 stock movements. Summing them is real work, not a timed delay.
CREATE TABLE equipment (id integer PRIMARY KEY, name text NOT NULL);
INSERT INTO equipment SELECT n, 'Kit ' || lpad(n::text, 3, '0') FROM generate_series(1,100) n;
CREATE TABLE movement (equipment_id integer REFERENCES equipment(id), delta integer NOT NULL);
INSERT INTO movement
SELECT i, CASE WHEN j = 1 THEN 10 + i % 17
               WHEN j <= 499 AND j % 2 = 0 THEN 1
               WHEN j <= 499 THEN -1 ELSE 0 END
FROM generate_series(1,100) i CROSS JOIN generate_series(1,500) j;
CREATE INDEX movement_item ON movement(equipment_id);
ANALYZE;
