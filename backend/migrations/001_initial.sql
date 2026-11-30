CREATE TABLE datasets (id INTEGER PRIMARY KEY, name VARCHAR(180) NOT NULL, source VARCHAR(20) NOT NULL, created_at TIMESTAMP NOT NULL);
CREATE TABLE complaints (id INTEGER PRIMARY KEY, dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE, complaint_id VARCHAR(100) NOT NULL, complaint_text TEXT NOT NULL, date DATE, location VARCHAR(200), department VARCHAR(140), category VARCHAR(120), subcategory VARCHAR(120), status VARCHAR(60), resolution_text TEXT, priority VARCHAR(40), confidence FLOAT, synthetic BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMP NOT NULL);
CREATE INDEX ix_complaints_dataset_date ON complaints(dataset_id, date);
CREATE INDEX ix_complaints_dataset_category ON complaints(dataset_id, category);
