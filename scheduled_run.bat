@echo off
cd /d D:\nsq-india
call .venv\Scripts\activate.bat
python scraper\run_pipeline.py >> logs\pipeline.log 2>&1
