install python
add python path and script path 
check if python is installed by :C:\Users\saraa\AppData\Local\Programs\Python\Python313\python.exe --version OR py -3 --version
py -m venv .venv       # Create a virtual environment
.venv\Scripts\activate # Activate it
pip install -e ".[dev]"
py -m pip cache purge

# Safe cleanup command that ignores missing files/dirs
Get-ChildItem -Path . -Include build, dist, *.egg-info, .eggs, __pycache__ -Recurse -ErrorAction SilentlyContinue | 
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# Clean src directory specifically
if (Test-Path src) {
    Get-ChildItem -Path src -Filter *.egg-info -Recurse -ErrorAction SilentlyContinue | 
    Remove-Item -Recurse -Force
}

# Remove all build artifacts
Remove-Item -Recurse -Force build, dist, src\*.egg-info, .eggs, __pycache__, .pytest_cache, .mypy_cache -ErrorAction SilentlyContinue

# Remove virtual environment
Remove-Item -Recurse -Force .venv

# Verify no remaining egg-info files
Get-ChildItem -Recurse -Filter *.egg-info

py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"


py app.py
py -m pip install flask werkzeug
py -m pip install --user flask
py -m pip list | Select-String Werkzeug
py -m pip install confluent_kafka
venv\Scripts\activate
$env:TESTING="True"; pytest tests/api_tests/test_registeration.py -v


# Access Kafka container shell
docker exec -it user-registeration-microservice-kafka-1 bash

# Test MongoDB connectivity
ping mongodb  # Should resolve to MongoDB's IP
nc -zv mongodb 27017  # Check MongoDB port

# Test ZooKeeper connectivity
nc -zv zookeeper 2181  # Check ZooKeeper port

# Access MongoDB container shell
docker exec -it mongodb bash

# Test Kafka connectivity
ping kafka  # Should resolve to Kafka's IP
nc -zv kafka 9092  # Check Kafka port

#create a topic
docker exec -it user-registeration-microservice-kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --create --topic user-registeration-events --partitions 3 --replication-factor 1
#list topics 
docker exec -it user-registeration-microservice-kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
#Check if Kafka is running
docker ps | Select-String "kafka"
#View Kafka logs
docker logs user-registeration-microservice-kafka-1

If Still Broken - Manual pip Installation
powershell
# Download get-pip.py
curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

# Install pip manually
python get-pip.py --force-reinstall

# Cleanup
Remove-Item get-pip.py

# Connect to Redis CLI
redis-cli

# Check if password is required
127.0.0.1:6379> CONFIG GET requirepass
1- "requirepass"
2- ""  # Empty means no password required

#Mongodb Here's how to properly authenticate and check the parameter locally:
docker-compose exec mongodb mongosh "mongodb://admin:password@localhost:27017/admin" --eval "
  db.adminCommand({getParameter: 1, enableLocalhostAuthBypass: 1})"