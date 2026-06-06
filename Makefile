build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

db-init:
	docker-compose exec -T postgres-db sh -c 'for f in /docker-entrypoint-initdb.d/*.sql; do psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -f "$$f"; done'

ingest:
	python pipeline/run_ingestion.py

nlp:
	python pipeline/run_nlp.py

test:
	pytest tests/ -v

format:
	black .

airflow-init:
	docker-compose up airflow-init
