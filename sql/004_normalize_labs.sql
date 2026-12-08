-- =============================================================================
-- 004_normalize_labs.sql
-- Normalize the reported_by text column into state + lab tables.
--
-- Design:
--   - state(id, name, slug, code)            — 28 states + 8 UTs, seeded.
--   - lab(id, name, city, state_id, aliases) — canonical labs, each with
--       an aliases TEXT[] of substrings/variants seen in PDFs.
--   - nsq_alerts.lab_id BIGINT FK            — nullable; keeps reported_by
--       string as a compatibility column.
--
-- The backfill matches reported_by against each lab's aliases using
-- whitespace-collapsed, lowercased comparison, which handles the
-- character-spaced extraction junk ("T e l a n g a n a").
-- =============================================================================

-- --------------------------------------------------------------------------
-- 1. STATE
-- --------------------------------------------------------------------------
CREATE TABLE state (
    id    BIGSERIAL PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    slug  TEXT NOT NULL UNIQUE,
    code  TEXT          -- ISO 3166-2:IN like 'IN-MH', optional
);

INSERT INTO state (name, slug, code) VALUES
    -- 28 States
    ('Andhra Pradesh',    'andhra-pradesh',    'IN-AP'),
    ('Arunachal Pradesh', 'arunachal-pradesh', 'IN-AR'),
    ('Assam',             'assam',             'IN-AS'),
    ('Bihar',             'bihar',             'IN-BR'),
    ('Chhattisgarh',      'chhattisgarh',      'IN-CT'),
    ('Goa',               'goa',               'IN-GA'),
    ('Gujarat',           'gujarat',           'IN-GJ'),
    ('Haryana',           'haryana',           'IN-HR'),
    ('Himachal Pradesh',  'himachal-pradesh',  'IN-HP'),
    ('Jharkhand',         'jharkhand',         'IN-JH'),
    ('Karnataka',         'karnataka',         'IN-KA'),
    ('Kerala',            'kerala',            'IN-KL'),
    ('Madhya Pradesh',    'madhya-pradesh',    'IN-MP'),
    ('Maharashtra',       'maharashtra',       'IN-MH'),
    ('Manipur',           'manipur',           'IN-MN'),
    ('Meghalaya',         'meghalaya',         'IN-ML'),
    ('Mizoram',           'mizoram',           'IN-MZ'),
    ('Nagaland',          'nagaland',          'IN-NL'),
    ('Odisha',            'odisha',            'IN-OR'),
    ('Punjab',            'punjab',            'IN-PB'),
    ('Rajasthan',         'rajasthan',         'IN-RJ'),
    ('Sikkim',            'sikkim',            'IN-SK'),
    ('Tamil Nadu',        'tamil-nadu',        'IN-TN'),
    ('Telangana',         'telangana',         'IN-TG'),
    ('Tripura',           'tripura',           'IN-TR'),
    ('Uttar Pradesh',     'uttar-pradesh',     'IN-UP'),
    ('Uttarakhand',       'uttarakhand',       'IN-UT'),
    ('West Bengal',       'west-bengal',       'IN-WB'),
    -- 8 Union Territories
    ('Andaman and Nicobar Islands', 'andaman-and-nicobar-islands', 'IN-AN'),
    ('Chandigarh',                  'chandigarh',                  'IN-CH'),
    ('Dadra and Nagar Haveli and Daman and Diu',
                                    'dadra-nagar-haveli-daman-diu','IN-DH'),
    ('Delhi',                       'delhi',                       'IN-DL'),
    ('Jammu and Kashmir',           'jammu-and-kashmir',           'IN-JK'),
    ('Ladakh',                      'ladakh',                      'IN-LA'),
    ('Lakshadweep',                 'lakshadweep',                 'IN-LD'),
    ('Puducherry',                  'puducherry',                  'IN-PY');


-- --------------------------------------------------------------------------
-- 2. LAB
-- --------------------------------------------------------------------------
CREATE TABLE lab (
    id        BIGSERIAL PRIMARY KEY,
    name      TEXT NOT NULL,          -- canonical display name
    city      TEXT,
    state_id  BIGINT NOT NULL REFERENCES state(id),
    aliases   TEXT[] NOT NULL DEFAULT '{}',  -- substring patterns
    UNIQUE (name, state_id)
);

CREATE INDEX idx_lab_state ON lab(state_id);

-- Helper: insert lab by state slug, to keep seed data readable.
CREATE OR REPLACE FUNCTION _insert_lab(p_name TEXT, p_city TEXT, p_state_slug TEXT, p_aliases TEXT[])
RETURNS BIGINT LANGUAGE plpgsql AS $$
DECLARE v_state_id BIGINT;
BEGIN
    SELECT id INTO v_state_id FROM state WHERE slug = p_state_slug;
    INSERT INTO lab (name, city, state_id, aliases)
    VALUES (p_name, p_city, v_state_id, p_aliases)
    RETURNING id INTO v_state_id;
    RETURN v_state_id;
END; $$;

-- Seed labs. Aliases are substrings to match against reported_by (case-
-- insensitive, whitespace-collapsed). Longest/most-specific first per lab so
-- the backfill picks a good anchor.

-- West Bengal
SELECT _insert_lab('Central Drugs Laboratory, Kolkata', 'Kolkata', 'west-bengal',
    ARRAY['central drugs laboratory, 3, kyd street', 'cdl, kolkata', 'cdl kolkata']);
SELECT _insert_lab('CDSCO East Zone, Kolkata', 'Kolkata', 'west-bengal',
    ARRAY['cdsco east zone kolkata']);
SELECT _insert_lab('State Drugs Testing Laboratory, Kolkata', 'Kolkata', 'west-bengal',
    ARRAY['state drugs testing laboratory, kolkata',
          'state drug control & research lab, west bengal']);

-- Tamil Nadu
SELECT _insert_lab('Drugs Testing Laboratory, Chennai', 'Chennai', 'tamil-nadu',
    ARRAY['drugs testing laboratory, chennai']);
SELECT _insert_lab('Drugs Testing Laboratory, Madurai', 'Madurai', 'tamil-nadu',
    ARRAY['drugs testing laboratory, madurai', 'drugs testing laboratory madurai']);
SELECT _insert_lab('King Institute of Preventive Medicine & Research', 'Chennai', 'tamil-nadu',
    ARRAY['king institute of preventive medicine']);
SELECT _insert_lab('CDSCO South Zone, Chennai', 'Chennai', 'tamil-nadu',
    ARRAY['cdsco south zone chennai', 'cdsco, south zone, chennai',
          'cdsco, south zone chennai', 'cdsco zonal office chennai']);

-- Maharashtra
SELECT _insert_lab('FDA Laboratory, Mumbai', 'Mumbai', 'maharashtra',
    ARRAY['fda lab , mumbai', 'fda lab mumbai',
          'a.s kambli palghar-zone-1 fda, lab mumbai']);
SELECT _insert_lab('CDSCO West Zone, Mumbai', 'Mumbai', 'maharashtra',
    ARRAY['cdsco west zone mumbai', 'cdsco west-zone mumbai']);
SELECT _insert_lab('CDTL, Mumbai', 'Mumbai', 'maharashtra',
    ARRAY['cdtl-mumbai', 'cdtl, mumbai']);
SELECT _insert_lab('FDA Laboratory, Chhatrapati Sambhajinagar (Aurangabad)',
    'Chhatrapati Sambhajinagar', 'maharashtra',
    ARRAY['chhatrapati sambhajinagar', 'fda lab, m.s. chhatrapati']);
SELECT _insert_lab('State Drug Administration, Maharashtra', NULL, 'maharashtra',
    ARRAY['maharashtra']);

-- Kerala
SELECT _insert_lab('Drugs Testing Laboratory, Thiruvananthapuram', 'Thiruvananthapuram', 'kerala',
    ARRAY['drugs testing laboratory thiruvananthapuram',
          'drugs testing laboratory thiruvananthapura']);

-- Punjab
SELECT _insert_lab('State Drugs Laboratory, Punjab', NULL, 'punjab',
    ARRAY['state drugs laboratory, punjab']);

-- Karnataka
SELECT _insert_lab('CDSCO Bangalore', 'Bangalore', 'karnataka',
    ARRAY['cdsco bangalore', 'cdsco subzone bangalore',
          'cdsco subzonal office bangalore']);
SELECT _insert_lab('State Drug Administration, Karnataka', NULL, 'karnataka',
    ARRAY['karnataka']);

-- Jammu and Kashmir
SELECT _insert_lab('Modern Drug Testing Laboratory, Kathua', 'Kathua', 'jammu-and-kashmir',
    ARRAY['modern drug testing laboratory kathua']);
SELECT _insert_lab('Drug Testing Laboratory, Srinagar', 'Srinagar', 'jammu-and-kashmir',
    ARRAY['drug testing laboratory srinagar']);
SELECT _insert_lab('CFDL Jammu', 'Jammu', 'jammu-and-kashmir',
    ARRAY['cfdl jammu', 'cdsco sub-zone jammu']);
SELECT _insert_lab('Drug Control Department, Jammu & Kashmir', NULL, 'jammu-and-kashmir',
    ARRAY['drug control department jammu']);

-- Tripura
SELECT _insert_lab('State Drugs Testing Laboratory, Agartala', 'Agartala', 'tripura',
    ARRAY['state drugs testing laboratory, agartala']);

-- Puducherry
SELECT _insert_lab('State Drug Laboratory, Puducherry', 'Puducherry', 'puducherry',
    ARRAY['state lab, puducherry', 'state lab , puducherry', 'puducherry']);

-- Telangana
-- Character-spaced junk collapses to "statelabdrugscontrollaboratorytelangana"
SELECT _insert_lab('State Drug Control Laboratory, Telangana', 'Hyderabad', 'telangana',
    ARRAY['state lab, drugs control laboratory, telangana',
          'state lab drugs control laboratory telangana',
          'drugs control laboratory, telangana',
          'drugs control laboratory telangana']);
SELECT _insert_lab('CDSCO Hyderabad', 'Hyderabad', 'telangana',
    ARRAY['cdsco zonal office hyderabad', 'cdsco zonal office hyderabad',
          'cdsco hyderabad', 'cdsco, hyderabad', 'cdtl, hyderabad']);

-- Gujarat
SELECT _insert_lab('CDSCO Ahmedabad', 'Ahmedabad', 'gujarat',
    ARRAY['cdsco ahmedabad', 'cdsco, ahmedabad',
          'cdsco zonal office ahmedabad']);

-- Himachal Pradesh
SELECT _insert_lab('Drugs Testing Laboratory, Baddi', 'Baddi', 'himachal-pradesh',
    ARRAY['dtl baddi', 'drugs testing laboratory, baddi',
          'cdsco sub zone baddi', 'cdsco sub-zone baddi']);
SELECT _insert_lab('Drug Control Department, Himachal Pradesh', NULL, 'himachal-pradesh',
    ARRAY['drug control department himachal pradesh']);

-- Assam
SELECT _insert_lab('RDTL, Guwahati', 'Guwahati', 'assam',
    ARRAY['rdtl, guwahati', 'cdsco sub zone, guwahati',
          'drugs inspector, guwahati']);
SELECT _insert_lab('Drug Control Department, Assam', NULL, 'assam',
    ARRAY['drug control department assam', 'drug controller department assam',
          'drug control departmen t assam',
          'drug controller depertment goalpara']);

-- Uttar Pradesh / Ghaziabad
SELECT _insert_lab('CDSCO North Zone, Ghaziabad', 'Ghaziabad', 'uttar-pradesh',
    ARRAY['cdsco north zone ghaziabad', 'cdsco north zone',
          'cdsco ghaziabad', 'drug control departmen t ghaziabad']);

-- Uttarakhand
SELECT _insert_lab('State Food & Drug Testing Laboratory, Uttarakhand', NULL, 'uttarakhand',
    ARRAY['state food & drug testing laboratory uttarakhand']);

-- Rajasthan
SELECT _insert_lab('DTL, Jaipur', 'Jaipur', 'rajasthan',
    ARRAY['dtl,jaipur', 'dtl, jaipur']);
SELECT _insert_lab('DTL, Bikaner', 'Bikaner', 'rajasthan',
    ARRAY['dtl,bikaner', 'dtl, bikaner']);

-- Bihar
SELECT _insert_lab('Drug Control Department, Bihar', NULL, 'bihar',
    ARRAY['drug control department bihar', 'drug controller department bihar',
          'drug controller department gaya', 'drug controller department bhagalpur']);

-- Delhi
SELECT _insert_lab('Drug Control Department, Delhi', NULL, 'delhi',
    ARRAY['drug control department delhi', 'government of nct of delhi']);

-- Mizoram
SELECT _insert_lab('Drug Control Department, Mizoram', NULL, 'mizoram',
    ARRAY['drugs inspector, ajzawl', 'drug controller depertment mizoram',
          'drugs inspector, mizoram', 'drug control department mizoram']);

-- Nagaland
SELECT _insert_lab('Drug Control Department, Nagaland', NULL, 'nagaland',
    ARRAY['drug control department nagaland']);

-- Sikkim
SELECT _insert_lab('Drug Controller Department, Sikkim', NULL, 'sikkim',
    ARRAY['drug controller department sikkim']);

-- Jharkhand
SELECT _insert_lab('State Drug Testing Laboratory, Jharkhand', NULL, 'jharkhand',
    ARRAY['state drug testing laboratory, jharkhand',
          'drugs inspector, ranchii,jharkhand',
          'drugs inspector, ranchi']);

-- Odisha
SELECT _insert_lab('Drug Control Department, Odisha', NULL, 'odisha',
    ARRAY['drug control department odisha']);

-- Arunachal Pradesh
SELECT _insert_lab('Drug Control Department, Arunachal Pradesh', NULL, 'arunachal-pradesh',
    ARRAY['drug control department arunachal pradesh',
          'inspector of drugs, arunachal pradesh',
          'lnspector of drugs, arunachal pradesh']);

-- Madhya Pradesh
SELECT _insert_lab('CDTL Indore', 'Indore', 'madhya-pradesh',
    ARRAY['cdtl indore', 'cdsco indore']);

-- Andhra Pradesh
SELECT _insert_lab('CDSCO Visakhapatnam', 'Visakhapatnam', 'andhra-pradesh',
    ARRAY['cdsco visakhapatnam', 'cdsco port office visakhapatnam']);

DROP FUNCTION _insert_lab(TEXT, TEXT, TEXT, TEXT[]);


-- --------------------------------------------------------------------------
-- 3. nsq_alerts.lab_id
-- --------------------------------------------------------------------------
ALTER TABLE nsq_alerts
    ADD COLUMN lab_id BIGINT REFERENCES lab(id);

CREATE INDEX idx_nsq_alerts_lab ON nsq_alerts(lab_id);


-- --------------------------------------------------------------------------
-- 4. Backfill lab_id from reported_by, using normalized substring match.
--    Normalization: lowercase, strip all non-alphanumerics (handles the
--    "T e l a n g a n a" character-spaced junk from pdfplumber).
-- --------------------------------------------------------------------------
UPDATE nsq_alerts a
SET lab_id = l.id
FROM lab l
CROSS JOIN LATERAL unnest(l.aliases) AS alias
WHERE a.lab_id IS NULL
  AND a.reported_by IS NOT NULL
  AND REGEXP_REPLACE(LOWER(a.reported_by),    '[^a-z0-9]+', '', 'g')
      LIKE
      '%' || REGEXP_REPLACE(LOWER(alias),      '[^a-z0-9]+', '', 'g') || '%';
