-- [EN] Supabase schema; RLS blocks direct client access, the API connects as owner.
-- [PT] Esquema do Supabase; o RLS bloqueia acesso direto do cliente, a API conecta como dona.
CREATE TABLE rules (
	language VARCHAR(8) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
ALTER TABLE rules ENABLE ROW LEVEL SECURITY;
CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
CREATE TABLE consent_records (
	user_id VARCHAR(36) NOT NULL, 
	provider VARCHAR(30) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_consent_records_user_id ON consent_records (user_id);
ALTER TABLE consent_records ENABLE ROW LEVEL SECURITY;
CREATE TABLE documents (
	user_id VARCHAR(36) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	language VARCHAR(8) NOT NULL, 
	document_type VARCHAR(30) NOT NULL, 
	original_text TEXT NOT NULL, 
	current_text TEXT NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_documents_user_id ON documents (user_id);
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
CREATE TABLE jobs (
	user_id VARCHAR(36) NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	result JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_jobs_user_id ON jobs (user_id);
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
CREATE TABLE profile_exceptions (
	user_id VARCHAR(36) NOT NULL, 
	rule_id VARCHAR(3) NOT NULL, 
	phrase TEXT NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_profile_exceptions_user_id ON profile_exceptions (user_id);
ALTER TABLE profile_exceptions ENABLE ROW LEVEL SECURITY;
CREATE TABLE provider_configs (
	user_id VARCHAR(36) NOT NULL, 
	provider VARCHAR(30) NOT NULL, 
	enabled BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_provider_configs_user_id ON provider_configs (user_id);
ALTER TABLE provider_configs ENABLE ROW LEVEL SECURITY;
CREATE TABLE rule_versions (
	rule_id VARCHAR(36) NOT NULL, 
	definition JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(rule_id) REFERENCES rules (id) ON DELETE CASCADE
);
CREATE INDEX ix_rule_versions_rule_id ON rule_versions (rule_id);
ALTER TABLE rule_versions ENABLE ROW LEVEL SECURITY;
CREATE TABLE usage_records (
	user_id VARCHAR(36) NOT NULL, 
	provider VARCHAR(30) NOT NULL, 
	characters INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_usage_records_user_id ON usage_records (user_id);
ALTER TABLE usage_records ENABLE ROW LEVEL SECURITY;
CREATE TABLE writing_profiles (
	user_id VARCHAR(36) NOT NULL, 
	baseline TEXT NOT NULL, 
	preferences JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_writing_profiles_user_id ON writing_profiles (user_id);
ALTER TABLE writing_profiles ENABLE ROW LEVEL SECURITY;
CREATE TABLE analyses (
	document_id VARCHAR(36) NOT NULL, 
	rule_library_version VARCHAR(20) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE
);
CREATE INDEX ix_analyses_document_id ON analyses (document_id);
ALTER TABLE analyses ENABLE ROW LEVEL SECURITY;
CREATE TABLE document_versions (
	document_id VARCHAR(36) NOT NULL, 
	text TEXT NOT NULL, 
	accepted_edits JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE
);
CREATE INDEX ix_document_versions_document_id ON document_versions (document_id);
ALTER TABLE document_versions ENABLE ROW LEVEL SECURITY;
CREATE TABLE findings (
	analysis_id VARCHAR(36) NOT NULL, 
	data JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(analysis_id) REFERENCES analyses (id) ON DELETE CASCADE
);
CREATE INDEX ix_findings_analysis_id ON findings (analysis_id);
ALTER TABLE findings ENABLE ROW LEVEL SECURITY;
CREATE TABLE suggestions (
	analysis_id VARCHAR(36) NOT NULL, 
	data JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(analysis_id) REFERENCES analyses (id) ON DELETE CASCADE
);
CREATE INDEX ix_suggestions_analysis_id ON suggestions (analysis_id);
ALTER TABLE suggestions ENABLE ROW LEVEL SECURITY;
CREATE TABLE validations (
	analysis_id VARCHAR(36) NOT NULL, 
	result JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(analysis_id) REFERENCES analyses (id) ON DELETE CASCADE
);
CREATE INDEX ix_validations_analysis_id ON validations (analysis_id);
ALTER TABLE validations ENABLE ROW LEVEL SECURITY;
