-- Prophetic Medicine Knowledge Base — SQLite schema (v0.2.0)
-- All knowledge tables carry provenance columns (page/passage/claim ids) back to the book.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT
);

CREATE TABLE IF NOT EXISTS books (
  book_id TEXT PRIMARY KEY,
  title_ar TEXT NOT NULL,
  title_en TEXT,
  author_ar TEXT,
  author_en TEXT,
  language TEXT DEFAULT 'ar',
  direction TEXT DEFAULT 'rtl',
  source_pdf_name TEXT,
  source_pdf_sha256 TEXT,
  page_count INTEGER,
  rights_note TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS editions (
  edition_id TEXT PRIMARY KEY,
  book_id TEXT REFERENCES books(book_id),
  title TEXT,
  publisher TEXT,
  year_text TEXT,
  pages INTEGER,
  format TEXT,
  source_file TEXT,
  sha256 TEXT,
  rights_status TEXT,
  note TEXT
);

CREATE TABLE IF NOT EXISTS pages (
  page_number INTEGER PRIMARY KEY,
  book_id TEXT REFERENCES books(book_id),
  printed_page_number INTEGER,
  width_pt REAL,
  height_pt REAL,
  page_type TEXT,
  text_layer INTEGER,
  image_count INTEGER,
  needs_ocr INTEGER,
  ocr_engine TEXT,
  ocr_model TEXT,
  ocr_chars INTEGER,
  arabic_ratio REAL,
  heuristic_quality_score REAL,
  review_priority TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS chapters (
  chapter_id TEXT PRIMARY KEY,
  book_id TEXT REFERENCES books(book_id),
  chapter_number INTEGER,
  level INTEGER,
  title TEXT,
  title_search TEXT,
  page_start INTEGER,
  page_end INTEGER,
  parent_chapter_id TEXT REFERENCES chapters(chapter_id),
  heading_match_score REAL,
  heading_verified INTEGER,
  toc_index INTEGER
);

CREATE TABLE IF NOT EXISTS sections (
  section_id TEXT PRIMARY KEY,
  book_id TEXT REFERENCES books(book_id),
  chapter_id TEXT REFERENCES chapters(chapter_id),
  parent_section_id TEXT REFERENCES sections(section_id),
  section_number INTEGER,
  level INTEGER,
  title TEXT,
  title_search TEXT,
  page_start INTEGER,
  page_end INTEGER,
  heading_match_score REAL,
  heading_verified INTEGER,
  toc_index INTEGER
);

CREATE TABLE IF NOT EXISTS passages (
  passage_id TEXT PRIMARY KEY,
  book_id TEXT REFERENCES books(book_id),
  page_number INTEGER REFERENCES pages(page_number),
  printed_page_number INTEGER,
  chapter_id TEXT REFERENCES chapters(chapter_id),
  section_id TEXT REFERENCES sections(section_id),
  order_index INTEGER,
  text TEXT NOT NULL,
  text_search TEXT NOT NULL,
  n_chars INTEGER,
  n_words INTEGER,
  has_tashkeel INTEGER,
  release_status TEXT DEFAULT 'public'
);

CREATE TABLE IF NOT EXISTS categories (
  category_id TEXT PRIMARY KEY,
  name_ar TEXT NOT NULL,
  name_en TEXT,
  parent_id TEXT REFERENCES categories(category_id),
  entity_types_json TEXT,
  description TEXT
);

CREATE TABLE IF NOT EXISTS entities (
  entity_id TEXT PRIMARY KEY,
  name_ar TEXT NOT NULL,
  entity_type TEXT NOT NULL,
  category_id TEXT REFERENCES categories(category_id),
  scientific_name TEXT,
  scientific_name_status TEXT,
  identification_note TEXT,
  identification_source TEXT,
  mentions INTEGER DEFAULT 0,
  passage_count INTEGER DEFAULT 0,
  page_count INTEGER DEFAULT 0,
  first_page INTEGER,
  toc_section_id TEXT REFERENCES sections(section_id),
  has_dedicated_section INTEGER DEFAULT 0,
  status TEXT,
  release_status TEXT DEFAULT 'public'
);

-- External verification of the Latin scientific name / chemical identity attached to an entity
-- (GBIF Backbone + iNaturalist for taxa, PubChem for minerals/chemicals). Verification of the NAME
-- does not prove that the historical Arabic name refers to that taxon (see scientific_name_status).
CREATE TABLE IF NOT EXISTS taxonomy_verifications (
  entity_id TEXT PRIMARY KEY REFERENCES entities(entity_id),
  scientific_name_raw TEXT,
  verification_type TEXT,
  verification_status TEXT NOT NULL,
  accepted_name TEXT,
  canonical_name TEXT,
  rank TEXT,
  kingdom TEXT,
  family TEXT,
  genus TEXT,
  gbif_usage_key INTEGER,
  gbif_match_type TEXT,
  gbif_confidence REAL,
  gbif_taxon_status TEXT,
  inat_taxon_id INTEGER,
  inat_name TEXT,
  inat_rank TEXT,
  inat_active INTEGER,
  pubchem_cid INTEGER,
  molecular_formula TEXT,
  molecular_weight TEXT,
  sources TEXT,
  source_url TEXT,
  verified_at TEXT,
  notes TEXT,
  details_json TEXT,
  release_status TEXT DEFAULT 'public'
);

CREATE TABLE IF NOT EXISTS entity_aliases (
  alias_id INTEGER PRIMARY KEY AUTOINCREMENT,
  entity_id TEXT NOT NULL REFERENCES entities(entity_id),
  alias TEXT NOT NULL,
  alias_search TEXT NOT NULL,
  is_primary INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS entity_mentions (
  mention_id INTEGER PRIMARY KEY AUTOINCREMENT,
  entity_id TEXT NOT NULL REFERENCES entities(entity_id),
  passage_id TEXT NOT NULL REFERENCES passages(passage_id),
  page_number INTEGER,
  alias_matched TEXT,
  match_method TEXT,
  confidence REAL
);

CREATE TABLE IF NOT EXISTS plants (
  entity_id TEXT PRIMARY KEY REFERENCES entities(entity_id),
  scientific_name TEXT,
  scientific_name_status TEXT,
  identification_note TEXT,
  family TEXT,
  verification_notes TEXT
);

CREATE TABLE IF NOT EXISTS foods (
  entity_id TEXT PRIMARY KEY REFERENCES entities(entity_id),
  food_group TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS beverages (
  entity_id TEXT PRIMARY KEY REFERENCES entities(entity_id),
  notes TEXT
);

CREATE TABLE IF NOT EXISTS diseases (
  entity_id TEXT PRIMARY KEY REFERENCES entities(entity_id),
  category_id TEXT REFERENCES categories(category_id),
  notes TEXT
);

CREATE TABLE IF NOT EXISTS remedies (
  entity_id TEXT PRIMARY KEY REFERENCES entities(entity_id),
  method_category TEXT REFERENCES categories(category_id),
  notes TEXT
);

CREATE TABLE IF NOT EXISTS recipes (
  recipe_id TEXT PRIMARY KEY,
  book_id TEXT,
  passage_id TEXT REFERENCES passages(passage_id),
  page_number INTEGER,
  section_id TEXT REFERENCES sections(section_id),
  title TEXT,
  kind TEXT,
  form TEXT,
  text TEXT,
  quantities_json TEXT,
  actions_json TEXT,
  method_note TEXT,
  review_flag TEXT,
  verification_status TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
  recipe_id TEXT NOT NULL REFERENCES recipes(recipe_id),
  entity_id TEXT NOT NULL REFERENCES entities(entity_id),
  role TEXT,
  PRIMARY KEY (recipe_id, entity_id)
);

CREATE TABLE IF NOT EXISTS claims (
  claim_id TEXT PRIMARY KEY,
  book_id TEXT,
  passage_id TEXT REFERENCES passages(passage_id),
  page_number INTEGER,
  section_id TEXT REFERENCES sections(section_id),
  chapter_id TEXT REFERENCES chapters(chapter_id),
  claim_type TEXT NOT NULL,
  claim_text TEXT NOT NULL,
  attributed_to TEXT,
  source_document TEXT,
  source_page INTEGER,
  source_passage_id TEXT,
  historical_context TEXT,
  historical_context_type TEXT,
  modern_evidence_status TEXT DEFAULT 'not_reviewed',
  medical_safety_notes TEXT,
  verification_status TEXT,
  classification_method TEXT,
  classification_confidence REAL,
  review_flags_json TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS claim_entities (
  claim_id TEXT NOT NULL REFERENCES claims(claim_id),
  entity_id TEXT NOT NULL REFERENCES entities(entity_id),
  PRIMARY KEY (claim_id, entity_id)
);

CREATE TABLE IF NOT EXISTS hadiths (
  hadith_id TEXT PRIMARY KEY,
  book_id TEXT,
  passage_id TEXT REFERENCES passages(passage_id),
  page_number INTEGER,
  section_id TEXT REFERENCES sections(section_id),
  hadith_text TEXT NOT NULL,
  matn TEXT,
  narrator TEXT,
  source_reference_raw TEXT,
  source_book_guess TEXT,
  isnad_or_context_raw TEXT,
  footnote_marker TEXT,
  external_source_id TEXT REFERENCES external_sources(source_id),
  external_hadith_number TEXT,
  external_url TEXT,
  grade TEXT,
  grade_by TEXT,
  grade_source TEXT,
  verification_status TEXT,
  takhrij_status TEXT,
  verification_notes TEXT,
  classification_method TEXT,
  review_flags_json TEXT,
  release_status TEXT
);

-- LOCAL-ONLY extraction of the edition editor's footnote takhrij (rights unresolved, not independent
-- verification). Rows carry release_status='edition_restricted' and are excluded from public exports;
-- public hadiths.grade* columns remain NULL. Present in the local DB only (empty in public DB).
CREATE TABLE IF NOT EXISTS takhrij_hints (
  hint_id TEXT PRIMARY KEY,
  hadith_id TEXT REFERENCES hadiths(hadith_id),
  page_number INTEGER,
  footnote_marker TEXT,
  hint_text TEXT,
  grade_hint TEXT,
  books_json TEXT,
  numbers_json TEXT,
  hadith_match TEXT,
  source TEXT,
  confidence REAL,
  verification_status TEXT,
  release_status TEXT DEFAULT 'edition_restricted',
  note TEXT
);

CREATE TABLE IF NOT EXISTS quran_references (
  quran_ref_id TEXT PRIMARY KEY,
  book_id TEXT,
  passage_id TEXT REFERENCES passages(passage_id),
  page_number INTEGER,
  verse_text TEXT,
  reference_raw TEXT,
  surah_name TEXT,
  surah_number INTEGER,
  ayah INTEGER,
  verification_status TEXT,
  classification_method TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS citations (
  citation_id TEXT PRIMARY KEY,
  book_id TEXT,
  passage_id TEXT REFERENCES passages(passage_id),
  page_number INTEGER,
  target_type TEXT,
  target_id TEXT,
  citation_text TEXT,
  reference_raw TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS external_sources (
  source_id TEXT PRIMARY KEY,
  title TEXT,
  author TEXT,
  source_type TEXT,
  url TEXT,
  accessed_date TEXT,
  license TEXT,
  trust_note TEXT,
  verification_status TEXT
);

CREATE TABLE IF NOT EXISTS images (
  image_id TEXT PRIMARY KEY,
  source_type TEXT,
  entity_id TEXT REFERENCES entities(entity_id),
  file_path TEXT,
  width INTEGER,
  height INTEGER,
  page_number INTEGER,
  bbox_json TEXT,
  crop_method TEXT,
  source_url TEXT,
  source_page_url TEXT,
  author TEXT,
  license TEXT,
  license_url TEXT,
  attribution_text TEXT,
  retrieved_at TEXT,
  scientific_name TEXT,
  identification_status TEXT,
  verification_notes TEXT,
  review_status TEXT,
  publication_status TEXT,
  confidence REAL
);

CREATE TABLE IF NOT EXISTS entity_images (
  entity_id TEXT NOT NULL REFERENCES entities(entity_id),
  image_id TEXT NOT NULL REFERENCES images(image_id),
  role TEXT,
  confidence REAL,
  PRIMARY KEY (entity_id, image_id)
);

CREATE TABLE IF NOT EXISTS relations (
  relation_id TEXT PRIMARY KEY,
  src_entity_id TEXT,
  dst_entity_id TEXT,
  relation_type TEXT,
  weight INTEGER,
  evidence_passage_id TEXT,
  evidence_page INTEGER,
  method TEXT,
  confidence REAL,
  note TEXT
);

CREATE TABLE IF NOT EXISTS safety_notes (
  note_id TEXT PRIMARY KEY,
  book_id TEXT,
  passage_id TEXT REFERENCES passages(passage_id),
  page_number INTEGER,
  entity_id TEXT,
  note_text TEXT,
  note_source TEXT,
  note_type TEXT,
  modern_evidence_status TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS quality_reviews (
  review_id TEXT PRIMARY KEY,
  target_type TEXT,
  target_id TEXT,
  page_number INTEGER,
  issue_type TEXT,
  severity TEXT,
  description TEXT,
  status TEXT DEFAULT 'open',
  created_at TEXT
);

CREATE TABLE IF NOT EXISTS knowledge_cards (
  card_id TEXT PRIMARY KEY,
  entity_id TEXT REFERENCES entities(entity_id),
  title TEXT,
  category_id TEXT,
  category_name_ar TEXT,
  summary_ar TEXT,
  summary_method TEXT,
  scientific_name TEXT,
  scientific_name_status TEXT,
  mentions INTEGER,
  passage_count INTEGER,
  page_count INTEGER,
  card_confidence REAL,
  verification_status TEXT,
  modern_evidence_status TEXT,
  review_flags_json TEXT,
  benefits_json TEXT,
  release_status TEXT
);

CREATE TABLE IF NOT EXISTS card_passages (
  card_id TEXT NOT NULL REFERENCES knowledge_cards(card_id),
  passage_id TEXT NOT NULL REFERENCES passages(passage_id),
  role TEXT,
  PRIMARY KEY (card_id, passage_id, role)
);

CREATE TABLE IF NOT EXISTS ocr_pages (
  page_number INTEGER PRIMARY KEY,
  engine TEXT,
  model TEXT,
  text_chars INTEGER,
  arabic_words INTEGER,
  arabic_ratio REAL,
  elapsed_s REAL,
  error TEXT,
  created_at TEXT
);

CREATE TABLE IF NOT EXISTS ocr_quality (
  page_number INTEGER PRIMARY KEY,
  heuristic_quality_score REAL,
  review_priority TEXT,
  flags_json TEXT,
  neighbor_median_chars INTEGER,
  repeated_ngram_max INTEGER,
  mean_conf REAL,
  quality_method TEXT
);

CREATE TABLE IF NOT EXISTS search_docs (
  doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,
  ref_id TEXT NOT NULL,
  title TEXT,
  body TEXT,
  body_norm TEXT,
  release_status TEXT
);

CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
  title, body_norm, content='search_docs', content_rowid='doc_id', tokenize='unicode61 remove_diacritics 0'
);
