#!/bin/bash
# Fix file permissions for root-owned files

echo "Fixing permissions for vendors directory and venv..."

# Fix vendors directory
if [ -d "vendors" ]; then
    sudo chown -R fareed:fareed vendors/
    sudo chmod -R u+rw vendors/
    echo "✅ vendors/ permissions fixed"
fi

# Remove venv directory
if [ -d "venv" ]; then
    sudo rm -rf venv
    echo "✅ venv/ directory removed"
fi

# Fix any other root-owned files
sudo chown fareed:fareed dynamic_devices.json 2>/dev/null
sudo chown fareed:fareed config.py 2>/dev/null
sudo chown fareed:fareed enhanced_working_ui.py 2>/dev/null

echo ""
echo "All permissions fixed! Now run:"
echo "  git add ."
echo "  git status"
