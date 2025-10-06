#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}Starting Agent Service...${NC}"

# Ensure we're in the right directory
cd "$(dirname "$0")"

# Ensure PYTHONPATH is set correctly
export PYTHONPATH=.

# Check if Ollama is running, if not start it
if ! pgrep -x "ollama" > /dev/null; then
    echo -e "${BLUE}Starting Ollama service...${NC}"
    ollama serve &
    sleep 2  # Give Ollama time to start
fi

# Kill any existing Python processes running main.py
echo -e "${BLUE}Cleaning up any existing processes...${NC}"
pkill -f "python -m src.main"

# Ensure virtual environment is active
if [ ! -f ".venv/bin/python" ]; then
    echo -e "${BLUE}Creating virtual environment...${NC}"
    python3 -m venv .venv
fi

# Install requirements if needed
echo -e "${BLUE}Installing requirements...${NC}"
.venv/bin/pip install -r requirements.txt

# Start the agent
echo -e "${GREEN}Starting the agent...${NC}"
.venv/bin/python -m src.main