.PHONY: install run test build docker-run clean

install:
	pip install -r requirements.txt

run:
	python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log

test:
	pytest tests/ -v

build:
	docker build -t mlops-task .

docker-run:
	docker run --rm mlops-task

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null; true
