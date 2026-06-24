DROP TABLE IF EXISTS third_sku_import_template;
DROP TABLE IF EXISTS third_sku_import_template_field;
DROP TABLE IF EXISTS third_sku_import_field_mapping;
DROP TABLE IF EXISTS generation_job;

CREATE TABLE third_sku_import_template (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  platform_code TEXT NOT NULL DEFAULT '',
  name TEXT NOT NULL DEFAULT '',
  version TEXT NOT NULL DEFAULT 'v1.0',
  status INTEGER NOT NULL DEFAULT 1,
  created_at TEXT DEFAULT NULL,
  updated_at TEXT DEFAULT NULL,
  is_delete INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_template_platform_code ON third_sku_import_template(platform_code);

CREATE TABLE third_sku_import_template_field (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  template_id INTEGER NOT NULL DEFAULT 0,
  field_order INTEGER NOT NULL DEFAULT 0,
  field_code TEXT NOT NULL DEFAULT '',
  field_label TEXT NOT NULL DEFAULT '',
  parse_type TEXT NOT NULL DEFAULT 'custom',
  parse_key TEXT NOT NULL DEFAULT '',
  is_required INTEGER NOT NULL DEFAULT 0,
  default_value TEXT NOT NULL DEFAULT '',
  created_at TEXT DEFAULT NULL,
  updated_at TEXT DEFAULT NULL,
  is_delete INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_template_field_template_id ON third_sku_import_template_field(template_id);

CREATE TABLE third_sku_import_field_mapping (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mapping_code TEXT NOT NULL DEFAULT '',
  platfom_code TEXT NOT NULL DEFAULT '',
  mapping_field TEXT NOT NULL DEFAULT '',
  origin_value TEXT NOT NULL DEFAULT '',
  mapped_value TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '',
  created_at TEXT DEFAULT NULL,
  updated_at TEXT DEFAULT NULL,
  is_delete INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX idx_mapping_code ON third_sku_import_field_mapping(mapping_code);
CREATE INDEX idx_mapping_platform_code ON third_sku_import_field_mapping(platfom_code);
CREATE INDEX idx_mapping_origin_value ON third_sku_import_field_mapping(origin_value);

CREATE TABLE generation_job (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_no TEXT NOT NULL DEFAULT '',
  platforms TEXT NOT NULL DEFAULT '',
  sku_count INTEGER NOT NULL DEFAULT 0,
  success_count INTEGER NOT NULL DEFAULT 0,
  fail_count INTEGER NOT NULL DEFAULT 0,
  zip_path TEXT NOT NULL DEFAULT '',
  result_json TEXT NOT NULL DEFAULT '',
  error_message TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT '',
  finished_at TEXT NOT NULL DEFAULT ''
);

CREATE INDEX idx_generation_job_no ON generation_job(job_no);
