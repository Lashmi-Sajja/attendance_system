#!/bin/bash
set -e

source ../Prototype/backend/venv/bin/activate

echo "=== CSE ==="
python enroll_faculty.py --url "https://bvrithyderabad.edu.in/computer-science-and-engineering/faculty/" --dept CSE

echo "=== ECE ==="
python enroll_faculty.py --url "https://bvrithyderabad.edu.in/electronics-and-communication-engineering/faculty/" --dept ECE

echo "=== AIML ==="
python enroll_faculty.py --url "https://bvrithyderabad.edu.in/cse-artificial-intelligence-and-machine-learning/faculty/" --dept AIML

echo "=== EEE ==="
python enroll_faculty.py --url "https://bvrithyderabad.edu.in/electrical-and-electronics-engineering/faculty/" --dept EEE
