IMAGE_NAME=autotaqflow:latest
COMPOSE_FILE=docker-compose.yml
OUT_DIR=out
OUT_DEBUG_DIR=out_debug

build:
	docker compose -f $(COMPOSE_FILE) build

run:
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-run

debug:
	docker compose -f $(COMPOSE_FILE) up --build autotaqflow-debug

limit:
	@if [ -z "$$N" ]; then \
		echo "请指定 N，例如：make limit N=500"; \
	else \
		docker compose -f $(COMPOSE_FILE) run --rm autotaqflow-run python run_tagger.py --limit $$N; \
	fi

logs:
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-run

logs-debug:
	docker compose -f $(COMPOSE_FILE) logs -f autotaqflow-debug

clean:
	docker compose -f $(COMPOSE_FILE) down

review:
	@echo "⚡ AutoTagFlow：生成抽样文件 sample_for_review.csv ..."
	@docker compose -f $(COMPOSE_FILE) run --rm autotaqflow-run python -c "\
import pandas as pd; \
df = pd.read_csv('$(OUT_DIR)/tags.csv'); \
sample_df = df.sample(n=min(50,len(df)), random_state=42); \
sample_df.to_csv('$(OUT_DIR)/sample_for_review.csv', index=False, encoding='utf-8-sig'); \
print('✅ 抽样文件生成完成：$(OUT_DIR)/sample_for_review.csv')"
