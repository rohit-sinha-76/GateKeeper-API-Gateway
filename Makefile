.PHONY: run test docker-build

run:
	uvicorn main:app --reload --port 8000

test:
	python -m pytest -v

docker-build:
	docker build -t gatekeeper-api-gateway .
