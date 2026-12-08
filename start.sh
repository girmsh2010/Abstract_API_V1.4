
#!/bin/bash

echo "=================================================="
echo "1. Populating/Updating Built-in External Database..."
echo "=================================================="
python populate_db.py

echo ""
echo "=================================================="
echo "2. Initializing SQL Workbench Database Tables & Starting FastAPI..."
echo "=================================================="
python main.py